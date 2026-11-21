"""Servicio de lógica de negocio de pedidos."""

from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy.exc import IntegrityError
from core.exceptions.order import (
    OrderBadRequestError,
    OrderConflictError,
    OrderCutoffError,
    OrderForbiddenError,
    OrderNotFoundError,
    OrderValidationError,
)
from core.models.order import Order
from core.repositories.order_repository import OrderRepository
from core.services.user_service import UserService
from core.services.sector_service import SectorService
from core.services.role_service import RoleService
from core.services.request_detail_service import RequestDetailService
from core.services.system_setting_service import SystemSettingService
from core.constants.roles import ROLE_JEFE_DE_SERVICIO
from core.utils.dates import ZONA_AR, generate_date_range
from core.validators.order_validator import OrderCreateDTO


class OrderService:
    """
    Servicio encargado de la lógica de negocio y orquestación de Pedidos (Orders).
    """

    @staticmethod
    def closed_dates(dates: list[date], *, cutoff: time | None = None) -> list[date]:
        """Fechas que ya superaron el horario de corte.

        El corte de Ajustes es la hora límite del día anterior. Con corte a
        las 18:00, el pedido del jueves sigue abierto el miércoles a las
        18:00 en punto y cierra en el instante siguiente. Se compara contra
        el reloj en hora de Argentina.
        """
        if not dates:
            return []
        limit = cutoff if cutoff is not None else SystemSettingService.get().order_cutoff
        moment = datetime.now(ZONA_AR)
        closed: list[date] = []
        for day in sorted(set(dates)):
            deadline = datetime.combine(day - timedelta(days=1), limit, tzinfo=ZONA_AR)
            if moment > deadline:
                closed.append(day)
        return closed

    @staticmethod
    def _reject_if_closed(dates: list[date]) -> None:
        """No guarda ningún día si alguna fecha de la lista ya superó el corte."""
        closed = OrderService.closed_dates(dates)
        if closed:
            raise OrderCutoffError(closed)

    @staticmethod
    def dates_of(order: Order) -> list[date]:
        """Días del pedido. Si no tiene viandas, queda la fecha de carga."""
        days = {detail.meal_date for detail in order.requests}
        if not days:
            days.add(order.load_date)
        return sorted(days)

    @staticmethod
    def user_has_orders(user_id: int) -> bool:
        """True si el usuario creó al menos un pedido como jefe de servicio."""
        return OrderRepository.exists_for_service_chief(user_id)

    @staticmethod
    def sector_has_orders(sector_id: int) -> bool:
        """True si el sector tiene al menos un pedido asociado."""
        return OrderRepository.exists_for_sector(sector_id)

    @staticmethod
    def create_orders_for_period(
        order_dto: OrderCreateDTO,
        start_date: date,
        end_date: date,
        meal_data: dict,
        excluded_dates: set[date] | None = None,
    ) -> list[Order]:
        """
        Servicio orquestador atómico para la regla 'Un pedido por sector y fecha':
        - En cargas diarias, semanales o mensuales, genera un Pedido (Order) independiente
          por cada día del período (excluyendo días puntuales si se indicaron).
        - Si alguna fecha del rango ya superó el horario de corte, no registra ningún día (400).
        - Si alguna fecha del rango ya posee un pedido en el sector, aborta toda la carga
          e informa en `fields.dates` cada fecha en conflicto junto con el `request_id` existente
          (409).
        """
        if start_date > end_date:
            raise OrderBadRequestError(
                "La fecha de inicio no puede ser posterior a la fecha de fin."
            )

        exclusions = excluded_dates or set()
        target_dates = [
            day for day in generate_date_range(start_date, end_date) if day not in exclusions
        ]
        if not target_dates:
            raise OrderBadRequestError(
                "El período seleccionado no contiene fechas válidas luego de aplicar las "
                "exclusiones."
            )

        try:
            OrderService._reject_if_closed(target_dates)

            errors = OrderService._validate_references(
                order_dto.service_chief_id, order_dto.sector_id
            )
            if errors:
                raise OrderValidationError(errors)

            # Paso 1: Validar que ninguna fecha del período tenga ya un pedido para el sector
            conflicts = OrderRepository.find_conflicts_for_sector_in_dates(
                order_dto.sector_id, target_dates
            )
            if conflicts:
                conflict_summary = ", ".join(c["date"] for c in conflicts)
                raise OrderConflictError(
                    f"Ya existen pedidos registrados para este sector en la(s) fecha(s): "
                    f"{conflict_summary}.",
                    fields={"dates": conflicts},
                )

            # Paso 2: Crear un Pedido y sus viandas por cada día del período en una única
            # transacción
            created_orders: list[Order] = []
            now_utc = datetime.now(timezone.utc)
            for day in target_dates:
                day_order = Order(
                    load_date=day,
                    service_chief_id=order_dto.service_chief_id,
                    sector_id=order_dto.sector_id,
                    updated_at=now_utc,
                )
                OrderRepository.save_with_flush(day_order)

                RequestDetailService.create_batch_requests(
                    order_id=day_order.id,
                    sector_id=day_order.sector_id,
                    start_date=day,
                    end_date=day,
                    meal_data=meal_data,
                )
                created_orders.append(day_order)

            # Paso 3: Confirmar transacción completa
            OrderRepository.commit()
            for o in created_orders:
                OrderRepository.refresh(o)
            return created_orders

        except IntegrityError:
            OrderRepository.rollback()
            raise OrderConflictError(
                "Ya existe un pedido registrado para este sector en una de las fechas indicadas."
            )
        except Exception:
            OrderRepository.rollback()
            raise

    @staticmethod
    def _validate_references(service_chief_id: int, sector_id: int) -> dict[str, str]:
        """Valida sector (existe/activo) y jefe (activo, rol Jefe, del sector); mapa de errores."""
        errors: dict[str, str] = {}

        # 1. Validar Sector
        sector = SectorService.find_by_id(sector_id)
        if not sector:
            errors["sector_id"] = "sector_not_found"
        elif not sector.is_active:
            errors["sector_id"] = "sector_inactive"

        # 2. Validar Jefe de Servicio
        chief = UserService.find_by_id(service_chief_id)
        if not chief:
            errors["service_chief_id"] = "chief_not_found"
        elif not chief.is_active:
            errors["service_chief_id"] = "chief_inactive"
        else:
            role = RoleService.get(chief.role_id)
            if not role or role.name != ROLE_JEFE_DE_SERVICIO:
                errors["service_chief_id"] = "chief_not_jefe"

            # El Jefe de Servicio debe estar asignado al sector para el cual está pidiendo
            if chief.sector_id != sector_id:
                errors["service_chief_id"] = "chief_not_in_sector"

        return errors

    @staticmethod
    def list_orders(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
        condition: str | None = None,
        statuses: list[str] | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> tuple[list[Order], int]:
        """Lista pedidos filtrados. Fecha/sector/comida van a SQL; el estado se aplica acá.

        Sin filtro de estado, la paginación es SQL. Con estado, se trae el set ya
        acotado por fecha (vistas diarias/semanales) y se pagina en memoria.
        """
        # El estado consolidado no vive en una columna: si hay que filtrarlo,
        # no se puede paginar en SQL sin duplicar la regla. El rango de fechas
        # mantiene el set chico (Etapa 2).
        repo_page = None if statuses else page
        repo_per_page = None if statuses else per_page

        orders, total = OrderRepository.list_orders(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
            condition=condition,
            page=repo_page,
            per_page=repo_per_page,
        )

        if statuses:
            allowed = {value.lower() for value in statuses}
            orders = [
                order for order in orders if OrderService.get_order_status(order).lower() in allowed
            ]
            total = len(orders)
            if page is not None and per_page is not None:
                page = max(1, page)
                per_page = max(1, per_page)
                start = (page - 1) * per_page
                orders = orders[start : start + per_page]

        return orders, total

    @staticmethod
    def get_by_id(order_id: int) -> Order | None:
        """Obtiene un pedido por su ID."""
        return OrderRepository.get_by_id(order_id)

    @staticmethod
    def find_by_sector_and_date(sector_id: int, target_date: date) -> Order | None:
        """Obtiene el pedido de un sector para una fecha si ya existe."""
        return OrderRepository.find_by_sector_and_date(sector_id, target_date)

    @staticmethod
    def save_with_flush(order: Order) -> Order:
        """Sincroniza el pedido en la sesión actual sin confirmar la transacción."""
        return OrderRepository.save_with_flush(order)

    @staticmethod
    def get_with_full_details(order_id: int) -> Order | None:
        """Obtiene un pedido con todas sus relaciones cargadas."""
        return OrderRepository.get_with_full_details(order_id)

    @staticmethod
    def get_order_status(order: Order) -> str:
        """Calcula el estado del pedido en base a su motivo de rechazo y autorizaciones."""
        if order.rejection_reason:
            return "Rechazado"

        if not order.requests:
            return "Vacío"

        autorizadas = 0
        rechazadas = 0

        for req in order.requests:
            if req.authorization:
                if req.authorization.status == "Autorizada":
                    autorizadas += 1
                elif req.authorization.status == "Rechazada":
                    rechazadas += 1

        total_procesadas = autorizadas + rechazadas
        total_viandas = len(order.requests)

        if total_procesadas == 0:
            return "Confirmado"
        elif total_procesadas < total_viandas:
            return "En Revisión"
        elif rechazadas == total_viandas:
            return "Rechazado"
        else:
            return "Autorizado"

    @staticmethod
    def delete_order(order_id: int, sector_id: int | None = None) -> None:
        """
        Elimina un pedido si cumple las reglas de negocio:
        - El pedido debe existir (404 si no existe).
        - Si sector_id viene, el pedido debe ser de ese sector (alcance del jefe).
        - Si alguna fecha del pedido ya superó el corte, no se elimina.
        - El estado debe ser 'Confirmado' (409 si ya fue autorizado o rechazado).
        """
        order = OrderRepository.get_by_id(order_id)
        if not order:
            raise OrderNotFoundError("El pedido no existe.")

        if sector_id is not None and order.sector_id != sector_id:
            raise OrderForbiddenError("No tiene permisos para eliminar un pedido de otro sector.")

        OrderService._reject_if_closed(OrderService.dates_of(order))

        status = OrderService.get_order_status(order)
        if status != "Confirmado":
            raise OrderConflictError(
                f"No se puede eliminar un pedido con estado '{status}'. Solo se pueden eliminar "
                "pedidos en estado 'Confirmado'."
            )

        OrderRepository.delete(order)

    @staticmethod
    def update_order(
        order_id: int,
        sector_id: int | None,
        start_date: date,
        end_date: date,
        meal_data: dict,
    ) -> Order:
        """
        Modifica un pedido si está en estado 'Confirmado' o 'Rechazado'.
        - Si sector_id viene, el pedido tiene que ser de ese sector (alcance del jefe).
        - Verifica que el pedido modificado siga correspondiendo a una única fecha.
        - Si alguna fecha del pedido o del rango nuevo ya superó el corte, no se modifica.
        - Si el pedido estaba en estado 'Rechazado', limpia rejection_reason para que
          vuelva a 'Confirmado' y sea revisable nuevamente por Alimentación.
        - Conserva el orden original de incorporación de las personas que permanecen,
          agrega las nuevas al final y promueve la primera excepción si se liberó un cupo regular.
        - Actualiza `order.updated_at` para el control de concurrencia optimista.
        """
        order = OrderRepository.get_by_id(order_id)
        if not order:
            raise OrderNotFoundError("Pedido no encontrado.")
        if sector_id is not None and order.sector_id != sector_id:
            raise OrderForbiddenError("No tiene permisos para modificar pedidos de otro sector.")
        if start_date != end_date:
            raise OrderBadRequestError(
                "Cada pedido corresponde a una única fecha por sector; no puede abarcar múltiples "
                "días."
            )

        OrderService._reject_if_closed(
            OrderService.dates_of(order) + generate_date_range(start_date, end_date)
        )
        status = OrderService.get_order_status(order)
        if status not in ("Confirmado", "Rechazado"):
            raise OrderConflictError(
                f"Solo se pueden modificar pedidos en estado 'Confirmado' o 'Rechazado'. El pedido "
                f"se encuentra en estado '{status}'."
            )

        for req in order.requests:
            if req.authorization and req.authorization.delivery is not None:
                raise OrderConflictError(
                    "No se puede modificar un pedido que ya cuenta con viandas entregadas."
                )

        if start_date != order.load_date:
            conflicts = OrderRepository.find_conflicts_for_sector_in_dates(
                order.sector_id, [start_date], exclude_order_id=order.id
            )
            if conflicts:
                raise OrderConflictError(
                    f"Ya existe otro pedido para el sector en la fecha {start_date.isoformat()}.",
                    fields={"dates": conflicts},
                )

        try:
            RequestDetailService.update_order_requests(
                order_id=order.id,
                sector_id=order.sector_id,
                start_date=start_date,
                end_date=end_date,
                meal_data=meal_data,
            )
            order.load_date = start_date
            order.rejection_reason = None
            order.updated_at = datetime.now(timezone.utc)
            OrderRepository.commit()
            OrderRepository.refresh(order)
            return order
        except IntegrityError as err:
            OrderRepository.rollback()
            if "uq_orders_sector_load_date" in str(err).lower():
                raise OrderConflictError(
                    f"Ya existe otro pedido registrado para el sector en la fecha "
                    f"{start_date.isoformat()}."
                )
            raise
        except Exception:
            OrderRepository.rollback()
            raise

    @staticmethod
    def serialize_order_summary(order: Order, requests_list: list | None = None) -> dict:
        """
        Serializa un pedido a JSON para listados de la API, calculando totales de comidas y menús.
        """
        reqs = requests_list if requests_list is not None else order.requests
        meals_count: dict[str, int] = {}
        menus_count: dict[str, int] = {}

        for r in reqs:
            m_type = r.meal_type.type if r.meal_type else str(r.meal_type_id)
            meals_count[m_type] = meals_count.get(m_type, 0) + 1
            menu_name = r.menu_type.name if r.menu_type else str(r.menu_type_id)
            menus_count[menu_name] = menus_count.get(menu_name, 0) + 1

        return {
            "id": order.id,
            "sector_id": order.sector_id,
            "sector_name": order.sector.name if order.sector else None,
            "load_date": order.load_date.isoformat(),
            "updated_at": order.updated_at.isoformat() if order.updated_at else None,
            "status": OrderService.get_order_status(order),
            "rejection_reason": order.rejection_reason,
            "total_requests": len(reqs),
            "totals_by_meal": meals_count,
            "totals_by_menu": menus_count,
        }

    @staticmethod
    def serialize_order_detail(order: Order) -> dict:
        """
        Serializa el detalle completo de un pedido, discriminando solicitadas y autorizadas
        (referencia).
        """
        requested_meals: dict[str, int] = {}
        requested_menus: dict[str, int] = {}
        authorized_meals: dict[str, int] = {}
        authorized_menus: dict[str, int] = {}
        total_authorized = 0
        has_reviews = False

        # Ordenar por ID ascendente para reflejar siempre el orden de incorporación
        sorted_requests = sorted(order.requests, key=lambda item: item.id or 0)

        details = []
        for r in sorted_requests:
            m_type = r.meal_type.type if r.meal_type else str(r.meal_type_id)
            menu_name = r.menu_type.name if r.menu_type else str(r.menu_type_id)

            requested_meals[m_type] = requested_meals.get(m_type, 0) + 1
            requested_menus[menu_name] = requested_menus.get(menu_name, 0) + 1

            auth_info = None
            if r.authorization:
                has_reviews = True
                auth_info = {
                    "id": r.authorization.id,
                    "status": r.authorization.status,
                    "is_delivered": bool(r.authorization.delivery is not None),
                }
                if r.authorization.status == "Autorizada":
                    total_authorized += 1
                    authorized_meals[m_type] = authorized_meals.get(m_type, 0) + 1
                    authorized_menus[menu_name] = authorized_menus.get(menu_name, 0) + 1

            details.append(
                {
                    "id": r.id,
                    "personnel_id": r.personnel_id,
                    "personnel_dni": r.personnel.dni if r.personnel else None,
                    "personnel_first_name": (r.personnel.first_name if r.personnel else None),
                    "personnel_last_name": (r.personnel.last_name if r.personnel else None),
                    "personnel_name": (
                        f"{r.personnel.last_name}, {r.personnel.first_name}"
                        if r.personnel
                        else None
                    ),
                    "meal_date": r.meal_date.isoformat(),
                    "meal_type_id": r.meal_type_id,
                    "meal_type": m_type,
                    "menu_type_id": r.menu_type_id,
                    "menu_type": menu_name,
                    "condition": r.condition,
                    "authorization": auth_info,
                }
            )

        response = {
            "id": order.id,
            "sector_id": order.sector_id,
            "sector_name": order.sector.name if order.sector else None,
            "load_date": order.load_date.isoformat(),
            "updated_at": order.updated_at.isoformat() if order.updated_at else None,
            "status": OrderService.get_order_status(order),
            "rejection_reason": order.rejection_reason,
            "total_requested": len(order.requests),
            "requested_totals": {
                "by_meal": requested_meals,
                "by_menu": requested_menus,
            },
            "requests": details,
        }

        if has_reviews:
            response["authorized_totals"] = {
                "total_authorized": total_authorized,
                "by_meal": authorized_meals,
                "by_menu": authorized_menus,
            }

        return response
