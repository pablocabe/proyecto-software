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
from core.services.order_service import OrderService
from core.services.personnel_service import PersonnelService
from core.services.user_service import UserService
from core.constants.authorizations import (
    AUTHORIZATION_STATUS_AUTORIZADA,
    AUTHORIZATION_STATUS_RECHAZADA,
    AUTHORIZATION_STATUSES,
    ORDER_STATUS_AUTORIZADO,
    ORDER_STATUS_RECHAZADO,
)
from core.utils.dates import (
    format_api_date,
    format_iso_datetime,
    next_monotonic_utc,
    parse_iso_datetime,
    same_instant_ms,
)
from core.validators.authorization_validator import AuthorizationItemDTO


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
        today = date.today()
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
        if expected_updated_at is None or order.updated_at is None:
            return

        try:
            expected_utc = parse_iso_datetime(expected_updated_at)
        except ValueError as exc:
            raise AuthorizationBadRequestError(
                {
                    "updated_at": "Formato de fecha y hora de última modificación inválido."
                }
            ) from exc

        if not same_instant_ms(order.updated_at, expected_utc):
            raise AuthorizationConflictError(
                "El pedido fue modificado mientras se revisaba. Recargue el pedido para operar sobre la versión actual."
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
    def calculate_order_totals(order: Order) -> dict[str, Any]:
        """Calcula de forma atómica los totales pedidos, autorizados y pendientes.

        Mantiene la condición Regular / Excepción y discrimina por comida y menú.
        """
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

        for req in order.requests:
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
                    authorized_by_meal[meal_name] = (
                        authorized_by_meal.get(meal_name, 0) + 1
                    )
                    authorized_by_menu[menu_name] = (
                        authorized_by_menu.get(menu_name, 0) + 1
                    )
                    if req.condition == "Regular":
                        authorized_regular += 1
                    else:
                        authorized_exception += 1
                elif auth.status == AUTHORIZATION_STATUS_RECHAZADA:
                    total_rejected += 1
            else:
                total_pending += 1

        total_requested = len(order.requests)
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
        """Obtiene el detalle completo de un pedido para su autorización (GET /api/authorizations/{request_id}).

        Retorna cantidades pedidas y autorizadas por separado, la marca de tiempo `updated_at`,
        el motivo de rechazo `rejection_reason` si existe y la lista nominada de viandas.
        """
        order = OrderService.get_with_full_details(order_id)
        if not order:
            raise AuthorizationNotFoundError(f"El pedido con ID {order_id} no existe.")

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
                        "first_name": (
                            req.personnel.first_name if req.personnel else None
                        ),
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
                            "is_delivered": (
                                (auth.delivery is not None) if auth else False
                            ),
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
                "id": (
                    order.service_chief.id
                    if order.service_chief
                    else order.service_chief_id
                ),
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
        """Autoriza o corrige de manera nominada las solicitudes de un pedido (PUT /api/authorizations/{request_id}).

        Reglas de negocio (Etapa 2):
        - 404 si el pedido no existe.
        - 409 si el pedido fue rechazado (order.rejection_reason o estado 'Rechazado').
        - 409 si el pedido corresponde a una fecha anterior a hoy.
        - 409 si alguna de las comidas del pedido ya fue entregada físicamente.
        - 409 si `expected_updated_at` no coincide con `order.updated_at` (concurrencia optimista).
        - Permite corregir pedidos que ya se encontraban en estado 'Autorizado'.
        - Registra autorizador, fecha/hora UTC y el estado anterior (`previous_status`) de cada vianda modificada.
        """
        AuthorizationService._validate_authorizer(authorizer_id, "authorization_update")

        order = OrderService.get_with_full_details(order_id)
        if not order:
            raise AuthorizationNotFoundError(f"El pedido con ID {order_id} no existe.")

        current_status = OrderService.get_order_status(order)
        if order.rejection_reason or current_status == ORDER_STATUS_RECHAZADO:
            raise AuthorizationConflictError(
                "No se puede autorizar ni modificar un pedido que ya fue rechazado."
            )

        if AuthorizationService._is_past_order(order):
            raise AuthorizationConflictError(
                "No se pueden autorizar ni corregir pedidos de días anteriores a la fecha actual."
            )

        # Invariante global del pedido: no modificar si alguna comida ya fue entregada
        if any(
            req.authorization and req.authorization.delivery is not None
            for req in order.requests
        ):
            raise AuthorizationConflictError(
                "No se puede modificar la autorización porque una o más comidas del pedido ya fueron entregadas."
            )

        # Control de concurrencia optimista
        AuthorizationService._verify_optimistic_concurrency(order, expected_updated_at)

        if not items:
            raise AuthorizationBadRequestError(
                {"items": "Debe enviar al menos una solicitud para autorizar."}
            )

        # Mapeo de solicitudes legítimas del pedido
        order_requests_map: dict[int, RequestDetail] = {
            req.id: req for req in order.requests
        }

        now_utc = next_monotonic_utc(order.updated_at)
        authorizations_to_save: list[Authorization] = []

        for item in items:
            req_id = (
                item.request_detail_id
                if isinstance(item, AuthorizationItemDTO)
                else item.get("request_detail_id")
            )
            status = (
                item.status
                if isinstance(item, AuthorizationItemDTO)
                else item.get("status")
            )

            if not req_id or req_id not in order_requests_map:
                raise AuthorizationBadRequestError(
                    {
                        "request_detail_id": f"La solicitud {req_id} no pertenece al pedido ID {order_id}."
                    }
                )

            if status not in AUTHORIZATION_STATUSES:
                raise AuthorizationBadRequestError(
                    {
                        "status": f"Estado de autorización inválido '{status}'. Valores permitidos: {', '.join(AUTHORIZATION_STATUSES)}."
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
        - Persiste `order.rejection_reason`, actualiza `order.updated_at` y marca las solicitudes como 'Rechazada'.
        """
        AuthorizationService._validate_authorizer(authorizer_id, "authorization_reject")

        cleaned_reason = reason.strip() if isinstance(reason, str) else ""
        if not cleaned_reason:
            raise AuthorizationBadRequestError(
                {"reason": "El motivo del rechazo es obligatorio."}
            )

        order = OrderService.get_with_full_details(order_id)
        if not order:
            raise AuthorizationNotFoundError(f"El pedido con ID {order_id} no existe.")

        if AuthorizationService._is_past_order(order):
            raise AuthorizationConflictError(
                "No se pueden rechazar pedidos de días anteriores a la fecha actual."
            )

        current_status = OrderService.get_order_status(order)
        if order.rejection_reason or current_status == ORDER_STATUS_RECHAZADO:
            raise AuthorizationConflictError("El pedido ya se encuentra rechazado.")

        if current_status == ORDER_STATUS_AUTORIZADO:
            raise AuthorizationConflictError(
                "No se puede rechazar un pedido que ya fue autorizado previamente. Corrija su autorización marcando las solicitudes como no autorizadas."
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

        Permite filtrar por rango de fechas, sector, tipo de comida, tipo de menú, condición y estado.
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
                        "condition": f"Condición inválida '{condition}'. Use 'regular', 'excepcion' o 'todas'."
                    }
                )

        # Obtenemos pedidos mediante OrderService
        orders = OrderService.list_orders(sector_id=sector_id)

        # Filtros en memoria para consistencia con OrderService.get_order_status
        filtered_orders: list[Order] = []
        for o in orders:
            # 1. Filtro por estado calculado
            order_status = OrderService.get_order_status(o)
            if status:
                st_clean = status.strip().lower()
                # Compatibilidad: 'confirmado' equivale a pendiente
                if st_clean == "pendiente" and order_status.lower() != "confirmado":
                    continue
                elif st_clean != "pendiente" and order_status.lower() != st_clean:
                    continue

            # 2. Filtro por rango de fechas
            order_requests = o.requests
            if start_date is not None:
                order_requests = [
                    r for r in order_requests if r.meal_date >= start_date
                ]
            if end_date is not None:
                order_requests = [r for r in order_requests if r.meal_date <= end_date]

            # 3. Filtro por tipo de comida
            if meal_type_id is not None:
                order_requests = [
                    r for r in order_requests if r.meal_type_id == meal_type_id
                ]

            # 4. Filtro por tipo de menú
            if menu_type_id is not None:
                order_requests = [
                    r for r in order_requests if r.menu_type_id == menu_type_id
                ]

            # 5. Filtro por condición (Regular / Excepcion)
            if normalized_condition is not None:
                order_requests = [
                    r for r in order_requests if r.condition == normalized_condition
                ]

            # Si el pedido no tiene viandas que cumplan los filtros de fecha/comida/menú/condición, se excluye
            if not order_requests and o.requests:
                continue

            filtered_orders.append(o)

        total_count = len(filtered_orders)

        # Paginación
        start_idx = (page - 1) * per_page
        end_idx = start_idx + per_page
        paginated = filtered_orders[start_idx:end_idx]

        results: list[dict[str, Any]] = []
        for o in paginated:
            totals = AuthorizationService.calculate_order_totals(o)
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
    def get_authorized_meals(
        *,
        specific_date: date | None = None,
        dni: str | None = None,
        name: str | None = None,
        sector_id: int | None = None,
        meal_type_id: int | None = None,
        person_id: int | None = None,
    ) -> list[dict[str, Any]]:
        """Consulta viandas autorizadas (GET /api/authorized-meals).

        Utilizado por Sector Comedor para verificar autorización y estado de entrega.
        """
        meals = AuthorizationRepository.get_authorized_meals(
            specific_date=specific_date,
            dni=dni,
            name=name,
            sector_id=sector_id,
            meal_type_id=meal_type_id,
            person_id=person_id,
        )

        results: list[dict[str, Any]] = []
        for req in meals:
            auth = req.authorization
            is_delivered = auth.delivery is not None if auth else False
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
                        "sector_id": req.personnel.sector_id,
                    },
                    "authorization_id": auth.id if auth else None,
                    "is_delivered": is_delivered,
                }
            )

        return results

    @staticmethod
    def export_authorized_meals_rows(
        *,
        start_date: date,
        end_date: date,
        dni: str | None = None,
        name: str | None = None,
        sector_id: int | None = None,
        meal_type_id: int | None = None,
    ) -> list[dict[str, str]]:
        """Una fila por persona para el CSV de GET /api/authorized-meals.

        Usa los mismos filtros que el listado JSON y el rango completo, sin
        paginar. Cada comida queda en Sí o No. El sector es el del pedido
        que autorizó la vianda; si hay más de uno, se listan.
        """
        meals = AuthorizationRepository.get_authorized_meals(
            start_date=start_date,
            end_date=end_date,
            dni=dni,
            name=name,
            sector_id=sector_id,
            meal_type_id=meal_type_id,
        )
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
            sector_name = ""
            if req.order is not None and req.order.sector is not None:
                sector_name = req.order.sector.name or ""
            elif person.sector is not None:
                sector_name = person.sector.name or ""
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
        """Consulta viandas autorizadas para una persona específica (GET /api/authorized-meals/{person_id})."""
        try:
            person = PersonnelService.get(person_id)
        except PersonnelNotFoundError:
            raise AuthorizationNotFoundError(
                f"La persona con ID {person_id} no existe."
            )

        target_date = meal_date or date.today()
        return AuthorizationService.get_authorized_meals(
            person_id=person_id,
            specific_date=target_date,
        )
