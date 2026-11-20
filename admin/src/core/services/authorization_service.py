"""Servicio de lógica de negocio de autorizaciones de pedidos."""

from datetime import datetime, date
from typing import Any

from core.exceptions.authorization import (
    AuthorizationBadRequestError,
    AuthorizationConflictError,
    AuthorizationForbiddenError,
    AuthorizationNotFoundError,
)
from core.exceptions.personnel import PersonnelNotFoundError
from core.models.authorization import Authorization
from core.models.order import Order
from core.models.request_detail import RequestDetail
from core.repositories.authorization_repository import AuthorizationRepository
from core.services.auth_service import AuthService
from core.services.meal_type_service import MealTypeService
from core.services.order_service import OrderService
from core.services.personnel_service import PersonnelService
from core.services.request_detail_service import RequestDetailService
from core.services.sector_service import SectorService
from core.services.user_service import UserService
from core.constants.authorizations import (
    AUTHORIZATION_STATUS_AUTORIZADA,
    AUTHORIZATION_STATUS_RECHAZADA,
    AUTHORIZATION_STATUSES,
    ORDER_STATUS_AUTORIZADO,
    ORDER_STATUS_CONFIRMADO,
    ORDER_STATUS_EN_REVISION,
    ORDER_STATUS_RECHAZADO,
    ORDER_STATUSES,
)
from core.utils.dates import (
    MAX_QUERY_RANGE_DAYS,
    date_range_exceeds_max,
    format_api_date,
    format_iso_datetime,
    generate_date_range,
    next_monotonic_utc,
    parse_iso_datetime,
    same_instant_ms,
    today_ar,
)
from core.validators.authorization_validator import AuthorizationItemDTO


def _resolve_order_statuses(
    status: str | None, *, pending_includes_review: bool
) -> list[str] | None:
    """Normaliza el query `status`/`pendiente` a estados de dominio."""
    if not status or not status.strip():
        return None
    st_clean = status.strip().lower()
    if st_clean == "pendiente":
        if pending_includes_review:
            return [ORDER_STATUS_CONFIRMADO, ORDER_STATUS_EN_REVISION]
        return [ORDER_STATUS_CONFIRMADO]
    matched = next((s for s in ORDER_STATUSES if s.lower() == st_clean), None)
    if matched is None:
        raise AuthorizationBadRequestError(
            {
                "status": (
                    f"Estado inválido '{status}'. Use confirmado, autorizado, "
                    "rechazado, en revisión o pendiente."
                )
            }
        )
    return [matched]


class AuthorizationService:
    """Servicio de dominio para la gestión y resolución de Autorizaciones de pedidos.

    Cumple estrictamente con las reglas de negocio del Enunciado §9 y Etapa 2:
    - Las cantidades autorizadas se calculan a partir de solicitudes nominadas.
    - No sobrescribe la información del pedido original.
    - Mantiene diferenciadas las cantidades pedidas y autorizadas.
    - Permite corregir pedidos ya autorizados mientras sean de hoy o futuros y sin entregas.
    - Aplica control de concurrencia optimista mediante `updated_at`.
    - Registra el motivo de rechazo obligatorio y el estado anterior de cada vianda modificada.
    """

    @staticmethod
    def _is_past_order(order: Order) -> bool:
        """Determina si un pedido corresponde a un día anterior a la fecha actual."""
        today = today_ar()
        if order.load_date < today:
            return True
        if order.requests and any(r.meal_date < today for r in order.requests):
            return True
        return False

    @staticmethod
    def _verify_optimistic_concurrency(
        order: Order, expected_updated_at: str | datetime | None
    ) -> None:
        """Verifica que el pedido no haya sido modificado desde que el cliente lo consultó."""
        if expected_updated_at is None or (
            isinstance(expected_updated_at, str) and not expected_updated_at.strip()
        ):
            raise AuthorizationBadRequestError(
                {"updated_at": "El campo updated_at es obligatorio para autorizar el pedido."}
            )
        if order.updated_at is None:
            return

        try:
            expected_utc = parse_iso_datetime(expected_updated_at)
        except ValueError as exc:
            raise AuthorizationBadRequestError(
                {"updated_at": "Formato de fecha y hora de última modificación inválido."}
            ) from exc

        if not same_instant_ms(order.updated_at, expected_utc):
            raise AuthorizationConflictError(
                "El pedido fue modificado mientras se revisaba. Recargue el pedido para operar "
                "sobre la versión actual."
            )

    @staticmethod
    def user_has_authorizations(user_id: int) -> bool:
        """True si el usuario firmó al menos una autorización."""
        return AuthorizationRepository.exists_for_authorizer(user_id)

    @staticmethod
    def _validate_authorizer(authorizer_id: int, permission: str) -> None:
        """Valida que el usuario exista, esté activo y tenga el permiso de la ruta.

        Autorizar pide ``authorization_update``. Rechazar pide
        ``authorization_reject``. No se compara el nombre del rol.
        """
        user = UserService.find_by_id(authorizer_id)
        if not user or not user.is_active:
            raise AuthorizationForbiddenError(
                "El usuario autorizador no existe o se encuentra inactivo."
            )

        if permission not in AuthService.permission_names_for(user):
            raise AuthorizationForbiddenError("No tenés permiso para esta operación.")

    @staticmethod
    def calculate_order_totals(
        order: Order, requests_list: list | None = None
    ) -> dict[str, Any]:
        """Calcula de forma atómica los totales pedidos, autorizados y pendientes.

        Mantiene la condición Regular / Excepción y discrimina por comida y menú.
        Si se pasa ``requests_list``, los totales se limitan a esas viandas (p. ej. filtros
        del listado); el ``status`` del pedido sigue calculándose sobre el pedido completo.
        """
        reqs = requests_list if requests_list is not None else order.requests

        requested_by_meal: dict[str, int] = {}
        requested_by_menu: dict[str, int] = {}
        requested_regular = 0
        requested_exception = 0

        authorized_by_meal: dict[str, int] = {}
        authorized_by_menu: dict[str, int] = {}
        authorized_regular = 0
        authorized_exception = 0

        total_rejected = 0
        total_pending = 0

        for req in reqs:
            meal_name = req.meal_type.type if req.meal_type else str(req.meal_type_id)
            menu_name = req.menu_type.name if req.menu_type else str(req.menu_type_id)

            # Acumulación de solicitados
            requested_by_meal[meal_name] = requested_by_meal.get(meal_name, 0) + 1
            requested_by_menu[menu_name] = requested_by_menu.get(menu_name, 0) + 1
            if req.condition == "Regular":
                requested_regular += 1
            else:
                requested_exception += 1

            # Acumulación de autorizados / rechazados / pendientes
            auth = req.authorization
            if auth is not None:
                if auth.status == AUTHORIZATION_STATUS_AUTORIZADA:
                    authorized_by_meal[meal_name] = authorized_by_meal.get(meal_name, 0) + 1
                    authorized_by_menu[menu_name] = authorized_by_menu.get(menu_name, 0) + 1
                    if req.condition == "Regular":
                        authorized_regular += 1
                    else:
                        authorized_exception += 1
                elif auth.status == AUTHORIZATION_STATUS_RECHAZADA:
                    total_rejected += 1
            else:
                total_pending += 1

        total_requested = len(reqs)
        total_authorized = sum(authorized_by_meal.values())
        status = OrderService.get_order_status(order)

        return {
            "status": status,
            "total_requested": total_requested,
            "total_authorized": total_authorized,
            "total_rejected": total_rejected,
            "total_pending": total_pending,
            "requested": {
                "by_meal": requested_by_meal,
                "by_menu": requested_by_menu,
                "regular": requested_regular,
                "exception": requested_exception,
            },
            "authorized": {
                "by_meal": authorized_by_meal,
                "by_menu": authorized_by_menu,
                "regular": authorized_regular,
                "exception": authorized_exception,
            },
        }

    @staticmethod
    def get_order_authorization_detail(order_id: int) -> dict[str, Any]:
        """Obtiene el detalle completo de un pedido para su autorización (GET
        /api/authorizations/{request_id}).

        Retorna cantidades pedidas y autorizadas por separado, la marca de tiempo `updated_at`,
        el motivo de rechazo `rejection_reason` si existe y la lista nominada de viandas.
        """
        order = OrderService.get_with_full_details(order_id)
        if not order:
            raise AuthorizationNotFoundError("El pedido solicitado no existe.")

        totals = AuthorizationService.calculate_order_totals(order)

        # Mapeo nominado de viandas
        nominated_requests: list[dict[str, Any]] = []
        for req in order.requests:
            auth = req.authorization
            nominated_requests.append(
                {
                    "request_detail_id": req.id,
                    "meal_date": format_api_date(req.meal_date),
                    "meal_type_id": req.meal_type_id,
                    "meal_type": req.meal_type.type if req.meal_type else None,
                    "menu_type_id": req.menu_type_id,
                    "menu_type": req.menu_type.name if req.menu_type else None,
                    "condition": req.condition,
                    "personnel": {
                        "id": req.personnel.id if req.personnel else req.personnel_id,
                        "dni": req.personnel.dni if req.personnel else None,
                        "first_name": (req.personnel.first_name if req.personnel else None),
                        "last_name": req.personnel.last_name if req.personnel else None,
                    },
                    "authorization": (
                        {
                            "id": auth.id if auth else None,
                            "status": auth.status if auth else None,
                            "previous_status": auth.previous_status if auth else None,
                            "processed_at": (
                                format_iso_datetime(auth.processed_at) if auth else None
                            ),
                            "authorizer_id": auth.authorizer_id if auth else None,
                            "is_delivered": ((auth.delivery is not None) if auth else False),
                        }
                        if auth
                        else None
                    ),
                }
            )

        return {
            "order_id": order.id,
            "sector_id": order.sector_id,
            "sector_name": order.sector.name if order.sector else None,
            "load_date": format_api_date(order.load_date),
            "updated_at": format_iso_datetime(order.updated_at),
            "rejection_reason": order.rejection_reason,
            "service_chief": {
                "id": (order.service_chief.id if order.service_chief else order.service_chief_id),
                "name": (
                    f"{order.service_chief.first_name} {order.service_chief.last_name}"
                    if order.service_chief
                    else None
                ),
            },
            "status": totals["status"],
            "totals": totals,
            "requests": nominated_requests,
        }

    @staticmethod
    def authorize_order(
        order_id: int,
        authorizer_id: int,
        items: list[AuthorizationItemDTO | dict[str, Any]],
        expected_updated_at: str | datetime | None = None,
    ) -> dict[str, Any]:
        """Autoriza o corrige de manera nominada las solicitudes de un pedido (PUT
        /api/authorizations/{request_id}).

        Reglas de negocio (Etapa 2):
        - 404 si el pedido no existe.
        - 409 si el pedido fue rechazado formalmente con motivo (order.rejection_reason).
        - 409 si el pedido corresponde a una fecha anterior a hoy.
        - 409 si alguna de las comidas del pedido ya fue entregada físicamente.
        - 409 si `expected_updated_at` no coincide con `order.updated_at` (concurrencia optimista).
        - Permite corregir pedidos que ya se encontraban en estado 'Autorizado'.
        - Registra autorizador, fecha/hora UTC y el estado anterior (`previous_status`) de cada
          vianda modificada.
        """
        AuthorizationService._validate_authorizer(authorizer_id, "authorization_update")

        order = OrderService.get_with_full_details(order_id)
        if not order:
            raise AuthorizationNotFoundError("El pedido solicitado no existe.")

        if order.rejection_reason:
            raise AuthorizationConflictError(
                "No se puede autorizar ni modificar un pedido que ya fue rechazado."
            )

        if AuthorizationService._is_past_order(order):
            raise AuthorizationConflictError(
                "No se pueden autorizar ni corregir pedidos de días anteriores a la fecha actual."
            )

        # Invariante global del pedido: no modificar si alguna comida ya fue entregada
        if any(
            req.authorization and req.authorization.delivery is not None for req in order.requests
        ):
            raise AuthorizationConflictError(
                "No se puede modificar la autorización porque una o más comidas del pedido ya "
                "fueron entregadas."
            )

        # Control de concurrencia optimista
        AuthorizationService._verify_optimistic_concurrency(order, expected_updated_at)

        if not items:
            raise AuthorizationBadRequestError(
                {"items": "Debe enviar al menos una solicitud para autorizar."}
            )

        # Mapeo de solicitudes legítimas del pedido
        order_requests_map: dict[int, RequestDetail] = {req.id: req for req in order.requests}

        now_utc = next_monotonic_utc(order.updated_at)
        authorizations_to_save: list[Authorization] = []

        for item in items:
            req_id = (
                item.request_detail_id
                if isinstance(item, AuthorizationItemDTO)
                else item.get("request_detail_id")
            )
            status = item.status if isinstance(item, AuthorizationItemDTO) else item.get("status")

            if not req_id or req_id not in order_requests_map:
                raise AuthorizationBadRequestError(
                    {
                        "request_detail_id": (
                            "La solicitud indicada no pertenece al pedido en revisión."
                        )
                    }
                )

            if status not in AUTHORIZATION_STATUSES:
                raise AuthorizationBadRequestError(
                    {
                        "status": (
                            f"Estado de autorización inválido '{status}'. Valores permitidos: "
                            f"{', '.join(AUTHORIZATION_STATUSES)}."
                        )
                    }
                )

            req = order_requests_map[req_id]
            existing_auth = req.authorization

            if existing_auth:
                if existing_auth.status != status:
                    existing_auth.previous_status = existing_auth.status
                    existing_auth.status = status
                    existing_auth.processed_at = now_utc
                    existing_auth.authorizer_id = authorizer_id
                elif existing_auth.processed_at is None:
                    existing_auth.processed_at = now_utc
                    existing_auth.authorizer_id = authorizer_id
                authorizations_to_save.append(existing_auth)
            else:
                new_auth = Authorization(
                    request_detail_id=req_id,
                    status=status,
                    previous_status=None,
                    processed_at=now_utc,
                    authorizer_id=authorizer_id,
                )
                authorizations_to_save.append(new_auth)

        order.updated_at = now_utc

        try:
            AuthorizationRepository.save_all_with_flush(authorizations_to_save)
            AuthorizationRepository.commit()
        except Exception:
            AuthorizationRepository.rollback()
            raise

        # Recalcular totales con el estado actualizado
        updated_order = OrderService.get_with_full_details(order_id) or order
        totals = AuthorizationService.calculate_order_totals(updated_order)

        return {
            "message": "Pedido actualizado exitosamente con las autorizaciones indicadas.",
            "order_id": updated_order.id,
            "status": totals["status"],
            "updated_at": format_iso_datetime(updated_order.updated_at),
            "rejection_reason": updated_order.rejection_reason,
            "totals": totals,
        }

    @staticmethod
    def reject_order(
        order_id: int,
        authorizer_id: int,
        reason: str | None = None,
    ) -> dict[str, Any]:
        """Rechaza completamente un pedido (POST /api/authorizations/{request_id}/reject).

        Reglas de negocio (Etapa 2):
        - 400 si falta el motivo del rechazo o está vacío.
        - 404 si el pedido no existe.
        - 409 si el pedido es de un día anterior a hoy.
        - 409 si el pedido ya estaba rechazado o autorizado, o tiene entregas físicas.
        - Persiste `order.rejection_reason`, actualiza `order.updated_at` y marca las solicitudes
          como 'Rechazada'.
        """
        AuthorizationService._validate_authorizer(authorizer_id, "authorization_reject")

        cleaned_reason = reason.strip() if isinstance(reason, str) else ""
        if not cleaned_reason:
            raise AuthorizationBadRequestError({"reason": "El motivo del rechazo es obligatorio."})

        order = OrderService.get_with_full_details(order_id)
        if not order:
            raise AuthorizationNotFoundError("El pedido solicitado no existe.")

        if AuthorizationService._is_past_order(order):
            raise AuthorizationConflictError(
                "No se pueden rechazar pedidos de días anteriores a la fecha actual."
            )

        current_status = OrderService.get_order_status(order)
        if order.rejection_reason or current_status == ORDER_STATUS_RECHAZADO:
            raise AuthorizationConflictError("El pedido ya se encuentra rechazado.")

        if current_status == ORDER_STATUS_AUTORIZADO:
            raise AuthorizationConflictError(
                "No se puede rechazar un pedido que ya fue autorizado previamente. Corrija su "
                "autorización marcando las solicitudes como no autorizadas."
            )

        # Verificar si alguna solicitud ya tiene entrega
        for req in order.requests:
            if req.authorization and req.authorization.delivery is not None:
                raise AuthorizationConflictError(
                    "No se puede rechazar un pedido con comidas ya entregadas."
                )

        now_utc = next_monotonic_utc(order.updated_at)
        order.rejection_reason = cleaned_reason
        order.updated_at = now_utc

        authorizations_to_save: list[Authorization] = []

        for req in order.requests:
            if req.authorization:
                if req.authorization.status != AUTHORIZATION_STATUS_RECHAZADA:
                    req.authorization.previous_status = req.authorization.status
                req.authorization.status = AUTHORIZATION_STATUS_RECHAZADA
                req.authorization.processed_at = now_utc
                req.authorization.authorizer_id = authorizer_id
                authorizations_to_save.append(req.authorization)
            else:
                new_auth = Authorization(
                    request_detail_id=req.id,
                    status=AUTHORIZATION_STATUS_RECHAZADA,
                    previous_status=None,
                    processed_at=now_utc,
                    authorizer_id=authorizer_id,
                )
                authorizations_to_save.append(new_auth)

        try:
            AuthorizationRepository.save_all_with_flush(authorizations_to_save)
            AuthorizationRepository.commit()
        except Exception:
            AuthorizationRepository.rollback()
            raise

        updated_order = OrderService.get_with_full_details(order_id) or order
        totals = AuthorizationService.calculate_order_totals(updated_order)

        return {
            "message": "El pedido ha sido rechazado completamente.",
            "order_id": updated_order.id,
            "status": ORDER_STATUS_RECHAZADO,
            "reason": cleaned_reason,
            "rejection_reason": cleaned_reason,
            "updated_at": format_iso_datetime(updated_order.updated_at),
            "totals": totals,
        }

    @staticmethod
    def list_authorizations(
        *,
        start_date: date | None = None,
        end_date: date | None = None,
        sector_id: int | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
        condition: str | None = None,
        status: str | None = None,
        page: int = 1,
        per_page: int = 25,
    ) -> tuple[list[dict[str, Any]], int]:
        """Lista pedidos para el Servicio de Alimentación (GET /api/authorizations).

        Permite filtrar por rango de fechas, sector, tipo de comida, tipo de menú, condición y
        estado.
        Devuelve información paginada con cantidades pedidas y autorizadas diferenciadas.
        """
        # Validar condición si se suministra
        normalized_condition: str | None = None
        if condition and condition.strip():
            cond_clean = condition.strip().lower().replace("ó", "o")
            if cond_clean == "regular":
                normalized_condition = "Regular"
            elif cond_clean in ("excepcion", "exception"):
                normalized_condition = "Excepcion"
            elif cond_clean not in ("todas", "all", "todos"):
                raise AuthorizationBadRequestError(
                    {
                        "condition": (
                            f"Condición inválida '{condition}'. Use 'regular', 'excepcion' o "
                            "'todas'."
                        )
                    }
                )

        orders, total_count = OrderService.list_orders(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
            condition=normalized_condition,
            statuses=_resolve_order_statuses(status, pending_includes_review=False),
            page=page,
            per_page=per_page,
        )

        results: list[dict[str, Any]] = []
        for o in orders:
            # Totales de la fila solo con viandas que matchean los filtros (como GET /requests).
            reqs = list(o.requests)
            if start_date is not None:
                reqs = [r for r in reqs if r.meal_date >= start_date]
            if end_date is not None:
                reqs = [r for r in reqs if r.meal_date <= end_date]
            if meal_type_id is not None:
                reqs = [r for r in reqs if r.meal_type_id == meal_type_id]
            if menu_type_id is not None:
                reqs = [r for r in reqs if r.menu_type_id == menu_type_id]
            if normalized_condition is not None:
                reqs = [r for r in reqs if r.condition == normalized_condition]
            totals = AuthorizationService.calculate_order_totals(o, reqs)
            results.append(
                {
                    "id": o.id,
                    "sector_id": o.sector_id,
                    "sector_name": o.sector.name if o.sector else None,
                    "load_date": format_api_date(o.load_date),
                    "updated_at": format_iso_datetime(o.updated_at),
                    "rejection_reason": o.rejection_reason,
                    "status": totals["status"],
                    "total_requested": totals["total_requested"],
                    "total_authorized": totals["total_authorized"],
                    "requested_by_meal": totals["requested"]["by_meal"],
                    "authorized_by_meal": totals["authorized"]["by_meal"],
                    "requested_by_menu": totals["requested"]["by_menu"],
                    "authorized_by_menu": totals["authorized"]["by_menu"],
                    "regular_count": totals["requested"]["regular"],
                    "exception_count": totals["requested"]["exception"],
                }
            )

        return results, total_count

    @staticmethod
    def _normalize_condition(condition: str | None) -> str | None:
        """Normaliza el filtro de condición ('Regular' / 'Excepcion' / None)."""
        if not condition or not condition.strip():
            return None
        cond_clean = condition.strip().lower().replace("ó", "o")
        if cond_clean == "regular":
            return "Regular"
        if cond_clean in ("excepcion", "exception"):
            return "Excepcion"
        if cond_clean in ("todas", "all", "todos"):
            return None
        raise AuthorizationBadRequestError(
            {
                "condition": (
                    f"Condición inválida '{condition}'. Use 'regular', 'excepcion' o 'todas'."
                )
            }
        )

    @staticmethod
    def get_authorized_meals(
        *,
        specific_date: date | None = None,
        dni: str | None = None,
        name: str | None = None,
        sector_id: int | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
        condition: str | None = None,
        person_id: int | None = None,
        pending_only: bool = False,
        page: int | None = None,
        per_page: int | None = None,
    ) -> tuple[list[dict[str, Any]], int]:
        """Consulta viandas autorizadas (GET /api/authorized-meals).

        Utilizado por Sector Comedor para verificar autorización y estado de entrega.
        Con `page`/`per_page` pagina; sin ellos devuelve el listado completo.
        """
        normalized_condition = AuthorizationService._normalize_condition(condition)
        meals, total = AuthorizationRepository.get_authorized_meals(
            specific_date=specific_date,
            dni=dni,
            name=name,
            sector_id=sector_id,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
            condition=normalized_condition,
            person_id=person_id,
            pending_only=pending_only,
            page=page,
            per_page=per_page,
        )

        results: list[dict[str, Any]] = []
        for req in meals:
            auth = req.authorization
            is_delivered = auth.delivery is not None if auth else False
            # Misma semántica que CSV/filtro: sector del pedido (residentes viven
            # en "Residentes" vía order; la ficha puede no tener sector).
            sector_id, sector_name = AuthorizationService._sector_from_request(req)
            results.append(
                {
                    "request_detail_id": req.id,
                    "meal_date": format_api_date(req.meal_date),
                    "meal_type_id": req.meal_type_id,
                    "meal_type": req.meal_type.type if req.meal_type else None,
                    "menu_type_id": req.menu_type_id,
                    "menu_type": req.menu_type.name if req.menu_type else None,
                    "condition": req.condition,
                    "personnel": {
                        "id": req.personnel.id,
                        "dni": req.personnel.dni,
                        "first_name": req.personnel.first_name,
                        "last_name": req.personnel.last_name,
                        "sector_id": sector_id,
                        "sector_name": sector_name or "Sin sector",
                    },
                    "authorization_id": auth.id if auth else None,
                    "is_delivered": is_delivered,
                }
            )

        return results, total

    @staticmethod
    def _sector_from_request(req: RequestDetail) -> tuple[int | None, str | None]:
        """Sector operativo de la vianda: pedido primero, luego ficha de personal."""
        if req.order is not None and req.order.sector is not None:
            return req.order.sector_id, req.order.sector.name or None
        if req.personnel is not None and req.personnel.sector is not None:
            return req.personnel.sector_id, req.personnel.sector.name or None
        return None, None

    @staticmethod
    def export_authorized_meals_rows(
        *,
        start_date: date,
        end_date: date,
        dni: str | None = None,
        name: str | None = None,
        sector_id: int | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
        condition: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, str]]:
        """Una fila por persona para el CSV de GET /api/authorized-meals.

        Usa los mismos filtros que el listado JSON y el rango completo, sin
        paginar. Cada comida queda en Sí o No. El sector es el del pedido
        que autorizó la vianda; si hay más de uno, se listan.
        """
        normalized_condition = AuthorizationService._normalize_condition(condition)
        allowed_statuses = _resolve_order_statuses(status, pending_includes_review=False)
        meals, _total = AuthorizationRepository.get_authorized_meals(
            start_date=start_date,
            end_date=end_date,
            dni=dni,
            name=name,
            sector_id=sector_id,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
            condition=normalized_condition,
        )
        if allowed_statuses is not None:
            allowed_set = set(allowed_statuses)
            meals = [
                req
                for req in meals
                if req.order is not None and OrderService.get_order_status(req.order) in allowed_set
            ]
        people: dict[int, dict[str, Any]] = {}
        for req in meals:
            person = req.personnel
            bucket = people.setdefault(
                person.id,
                {
                    "last_name": person.last_name or "",
                    "first_name": person.first_name or "",
                    "dni": person.dni or "",
                    "sectors": set(),
                    "menus": set(),
                    "meals": set(),
                },
            )
            _sector_id, sector_name = AuthorizationService._sector_from_request(req)
            if sector_name:
                bucket["sectors"].add(sector_name)
            if req.menu_type is not None and req.menu_type.name:
                bucket["menus"].add(req.menu_type.name)
            if req.meal_type is not None and req.meal_type.type:
                bucket["meals"].add(req.meal_type.type.strip().casefold())

        rows: list[dict[str, str]] = []
        ordered = sorted(
            people.values(),
            key=lambda item: (item["last_name"], item["first_name"], item["dni"]),
        )
        for bucket in ordered:
            full_name = ", ".join(
                part for part in (bucket["last_name"], bucket["first_name"]) if part
            )
            row = {
                "apellido y nombre": full_name,
                "DNI": bucket["dni"],
                "sector": ", ".join(sorted(bucket["sectors"])),
                "tipo de menú": ", ".join(sorted(bucket["menus"])),
            }
            for meal_name in ("desayuno", "almuerzo", "merienda", "cena"):
                row[meal_name] = "Sí" if meal_name in bucket["meals"] else "No"
            rows.append(row)
        return rows

    @staticmethod
    def get_authorized_meals_for_person(
        person_id: int,
        meal_date: date | None = None,
    ) -> list[dict[str, Any]]:
        """Consulta viandas autorizadas para una persona (GET /api/authorized-meals/{person_id})."""
        try:
            PersonnelService.get(person_id)
        except PersonnelNotFoundError:
            raise AuthorizationNotFoundError("La persona solicitada no existe.")

        target_date = meal_date or today_ar()
        results, _total = AuthorizationService.get_authorized_meals(
            person_id=person_id,
            pending_only=True,
            specific_date=target_date,
        )
        return results

    @staticmethod
    def get_authorization_dates(
        *,
        start_date: date,
        end_date: date,
        sector_id: int | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        """Obtiene las fechas del rango con pedidos registrados y sus conteos por estado (GET
        /api/authorization-dates).

        Se utiliza para pintar el calendario del Servicio de Alimentación y navegar solo entre días
        con datos.
        """
        if end_date < start_date:
            raise AuthorizationBadRequestError("El rango de fechas es inválido.")

        orders, _total = OrderService.list_orders(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            statuses=_resolve_order_statuses(status, pending_includes_review=True),
        )
        buckets: dict[date, dict[str, int]] = {}

        for o in orders:
            order_status = OrderService.get_order_status(o)
            if order_status == "Vacío":
                continue

            for day in OrderService.dates_of(o):
                if start_date <= day <= end_date:
                    counts = buckets.setdefault(
                        day,
                        {"pending": 0, "authorized": 0, "rejected": 0},
                    )
                    if order_status == ORDER_STATUS_AUTORIZADO:
                        counts["authorized"] += 1
                    elif order_status == ORDER_STATUS_RECHAZADO:
                        counts["rejected"] += 1
                    else:
                        counts["pending"] += 1

        return [
            {
                "date": format_api_date(day),
                "pending": counts["pending"],
                "authorized": counts["authorized"],
                "rejected": counts["rejected"],
                "total": counts["pending"] + counts["authorized"] + counts["rejected"],
            }
            for day, counts in sorted(buckets.items())
        ]

    @staticmethod
    def generate_resident_lunches(
        *,
        authorizer_id: int,
        start_date: date,
        end_date: date,
        excluded_person_ids: list[int] | None = None,
    ) -> dict[str, Any]:
        """Genera en una sola acción los almuerzos ya autorizados de los residentes activos (POST
        /api/resident-lunches).

        Reglas de negocio (Etapa 2):
        - Valida que el rango de fechas sea válido y no incluya fechas pasadas (400).
        - Verifica que exista el sector 'Residentes' activo (400).
        - Genera una solicitud de almuerzo ya autorizada por cada persona activa de tipo Residente y
          fecha.
        - No consume cupos de ningún sector.
        - Omite a quienes estén en la lista de exclusión o ya tengan el almuerzo asignado en esa
          fecha.
        - Si el pedido del sector 'Residentes' para una fecha ya existe, solo agrega los residentes
          que falten.
        """
        AuthorizationService._validate_authorizer(authorizer_id, "authorization_update")

        today = today_ar()
        if end_date < start_date:
            raise AuthorizationBadRequestError("El rango de fechas es inválido.")
        if date_range_exceeds_max(start_date, end_date):
            raise AuthorizationBadRequestError(
                f"El rango de fechas no puede superar los {MAX_QUERY_RANGE_DAYS} días."
            )
        if start_date < today or end_date < today:
            raise AuthorizationBadRequestError(
                "El rango de fechas no puede incluir fechas pasadas."
            )

        residentes_sector = SectorService.find_by_name("Residentes")
        if residentes_sector is None or not residentes_sector.is_active:
            raise AuthorizationBadRequestError(
                "No existe el sector 'Residentes' activo en el sistema."
            )

        almuerzo = MealTypeService.get_by_type("Almuerzo")
        if almuerzo is None:
            raise AuthorizationBadRequestError("No se encontró el tipo de comida 'Almuerzo'.")

        residents = PersonnelService.list_active_residents()
        target_dates = generate_date_range(start_date, end_date)
        excluded_set = set(excluded_person_ids or [])

        resident_ids = {r.id for r in residents}
        existing_assignments = RequestDetailService.get_existing_assignments_with_sector(
            personnel_ids=resident_ids,
            dates=target_dates,
        )

        now_utc = next_monotonic_utc(None)
        omitted: list[dict[str, Any]] = []
        generated_count = 0

        try:
            for day in target_dates:
                day_order: Order | None = OrderService.find_by_sector_and_date(
                    residentes_sector.id, day
                )
                day_requests: list[RequestDetail] = []

                for resident in residents:
                    full_name = f"{resident.first_name} {resident.last_name}".strip()

                    if resident.id in excluded_set:
                        omitted.append(
                            {
                                "person_id": resident.id,
                                "person_name": full_name,
                                "dni": resident.dni,
                                "date": format_api_date(day),
                                "reason": "Excluido manualmente.",
                            }
                        )
                        continue

                    conflict = existing_assignments.get((resident.id, day, almuerzo.id))
                    if conflict is not None:
                        sector_name = str(conflict["sector_name"])
                        omitted.append(
                            {
                                "person_id": resident.id,
                                "person_name": full_name,
                                "dni": resident.dni,
                                "date": format_api_date(day),
                                "sector_id": conflict["sector_id"],
                                "sector_name": sector_name,
                                "reason": (
                                    f"Ya tiene el almuerzo asignado en el pedido del sector "
                                    f"'{sector_name}'."
                                ),
                            }
                        )
                        continue

                    if not resident.menu_type_id:
                        omitted.append(
                            {
                                "person_id": resident.id,
                                "person_name": full_name,
                                "dni": resident.dni,
                                "date": format_api_date(day),
                                "reason": "No tiene tipo de menú asignado.",
                            }
                        )
                        continue

                    if day_order is None:
                        day_order = Order(
                            load_date=day,
                            service_chief_id=authorizer_id,
                            sector_id=residentes_sector.id,
                            updated_at=now_utc,
                        )
                        OrderService.save_with_flush(day_order)
                    else:
                        day_order.updated_at = now_utc

                    req = RequestDetail(
                        order_id=day_order.id,
                        personnel_id=resident.id,
                        meal_date=day,
                        condition="Regular",
                        meal_type_id=almuerzo.id,
                        menu_type_id=resident.menu_type_id,
                    )
                    day_requests.append(req)

                if day_requests:
                    RequestDetailService.save_all_with_flush(day_requests)
                    day_auths = [
                        Authorization(
                            request_detail_id=req.id,
                            status=AUTHORIZATION_STATUS_AUTORIZADA,
                            previous_status=None,
                            processed_at=now_utc,
                            authorizer_id=authorizer_id,
                        )
                        for req in day_requests
                    ]
                    AuthorizationRepository.save_all_with_flush(day_auths)
                    generated_count += len(day_requests)

            AuthorizationRepository.commit()
        except Exception:
            AuthorizationRepository.rollback()
            raise

        return {
            "message": "Generación de almuerzos de residentes completada.",
            "start_date": format_api_date(start_date),
            "end_date": format_api_date(end_date),
            "processed_at": format_iso_datetime(now_utc),
            "authorizer_id": authorizer_id,
            "generated_count": generated_count,
            "omitted_count": len(omitted),
            "omitted": omitted,
        }
