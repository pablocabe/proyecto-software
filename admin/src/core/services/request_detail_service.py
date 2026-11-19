"""Servicio de lógica de negocio de solicitudes de viandas."""

from datetime import date
from sqlalchemy.exc import IntegrityError

from core.exceptions.order import (
    OrderBadRequestError,
    OrderConflictError,
    OrderValidationError,
)
from core.models.request_detail import RequestDetail
from core.services.personnel_service import PersonnelService
from core.services.quota_service import QuotaService
from core.services.meal_type_service import MealTypeService
from core.services.sector_service import SectorService
from core.repositories.request_detail_repository import RequestDetailRepository
from core.constants.personnel_types import PERSONNEL_TYPE_PERSONAL_FIJO
from core.utils.dates import generate_date_range


class RequestDetailService:
    """
    Servicio de capa de negocio encargado de la gestión y validación de las solicitudes de viandas.
    """

    @staticmethod
    def get_by_id(request_id: int) -> RequestDetail | None:
        """Obtiene una vianda por su ID a través de su repositorio."""
        return RequestDetailRepository.get_by_id(request_id)

    @staticmethod
    def find_by_person_date_meal(
        personnel_id: int, meal_date: date, meal_type_id: int
    ) -> RequestDetail | None:
        """Busca una vianda por persona, fecha y comida a través de su repositorio."""
        return RequestDetailRepository.find_by_person_date_meal(
            personnel_id, meal_date, meal_type_id
        )

    @staticmethod
    def get_existing_assignments_with_sector(
        personnel_ids: set[int],
        dates: list[date],
        exclude_order_id: int | None = None,
    ) -> dict[tuple[int, date, int], dict[str, int | str]]:
        """Obtiene las viandas ya asignadas a las personas en las fechas indicadas junto con su
        sector."""
        return RequestDetailRepository.get_existing_assignments_with_sector(
            personnel_ids=personnel_ids,
            dates=dates,
            exclude_order_id=exclude_order_id,
        )

    @staticmethod
    def save_all_with_flush(
        request_details: list[RequestDetail],
    ) -> list[RequestDetail]:
        """Sincroniza un lote de viandas en la transacción actual sin confirmar."""
        return RequestDetailRepository.save_all_with_flush(request_details)

    @staticmethod
    def list_for_summary(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
    ) -> list[RequestDetail]:
        """Obtiene viandas cargando sus relaciones para cálculo de resúmenes."""
        return RequestDetailRepository.query_requests_for_summary(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
        )

    @staticmethod
    def _save_order_requests(
        order_id: int,
        sector_id: int,
        start_date: date,
        end_date: date,
        meal_data: dict,
        is_update: bool = False,
    ) -> list[RequestDetail]:
        """
        Valida, calcula condición (Regular o Excepción) según cupo disponible
        y persiste las viandas de un pedido.
        """
        # Normalizar datos de entrada y descartar comidas sin comensales
        normalized_meal_data: dict[int, list[int]] = {}
        all_person_ids: set[int] = set()

        for raw_meal_id, p_list in meal_data.items():
            try:
                meal_type_id = int(raw_meal_id)
            except (ValueError, TypeError):
                continue

            if not isinstance(p_list, (list, tuple, set)):
                continue

            valid_person_ids = []
            seen_person_ids = set()
            for raw_p_id in p_list:
                try:
                    p_id = int(raw_p_id)
                except (ValueError, TypeError):
                    continue

                if p_id not in seen_person_ids:
                    seen_person_ids.add(p_id)
                    valid_person_ids.append(p_id)
                    all_person_ids.add(p_id)

            if valid_person_ids:
                normalized_meal_data[meal_type_id] = valid_person_ids

        if not all_person_ids or not normalized_meal_data:
            raise OrderBadRequestError("No se seleccionó ninguna persona para el pedido.")

        if start_date > end_date:
            raise OrderBadRequestError(
                "La fecha de inicio no puede ser posterior a la fecha de fin."
            )
        fechas = generate_date_range(start_date, end_date)

        # Validar existencia y reglas de personal (HTTP 400 para inactivos o personal fijo de otro
        # sector)
        personas_db = PersonnelService.get_by_ids(all_person_ids)
        personas_dict = {p.id: p for p in personas_db}

        if len(personas_dict) != len(all_person_ids):
            raise OrderBadRequestError(
                "Algunas de las personas seleccionadas no existen en la base de datos."
            )

        for p in personas_db:
            if not p.is_active:
                raise OrderBadRequestError(
                    {
                        "personnel_id": (
                            f"La persona con ID {p.id} ({p.first_name} {p.last_name}) se encuentra "
                            "inactiva."
                        )
                    }
                )
            if p.personnel_type.name == PERSONNEL_TYPE_PERSONAL_FIJO and p.sector_id != sector_id:
                raise OrderBadRequestError(
                    {
                        "personnel_id": (
                            f"No se puede solicitar comida para Personal Fijo de otro sector "
                            f"(Persona ID: {p.id})."
                        )
                    }
                )
            if not p.menu_type_id:
                raise OrderBadRequestError(
                    {
                        "personnel_id": (
                            f"La persona {p.first_name} {p.last_name} no tiene un tipo de menú "
                            "asignado."
                        )
                    }
                )

        # Verificar viandas preexistentes en otros pedidos (incluyendo Residentes y almuerzos de
        # Residentes)
        existing_assignments = RequestDetailRepository.get_existing_assignments_with_sector(
            personnel_ids=all_person_ids,
            dates=fechas,
            exclude_order_id=order_id if is_update else None,
        )

        for meal_type_id, person_ids in normalized_meal_data.items():
            for fecha_actual in fechas:
                for p_id in person_ids:
                    conflict = existing_assignments.get((p_id, fecha_actual, meal_type_id))
                    if conflict is not None:
                        p = personas_dict.get(p_id)
                        p_name = f"{p.first_name} {p.last_name}" if p else f"ID {p_id}"
                        meal_name = conflict["meal_type"]
                        assigned_sector_name = conflict["sector_name"]
                        raise OrderConflictError(
                            f"La persona {p_name} ya tiene asignada la comida '{meal_name}' "
                            f"en la fecha {fecha_actual.isoformat()} para el sector "
                            f"'{assigned_sector_name}'.",
                            fields={
                                "person_id": p_id,
                                "person_name": p_name,
                                "date": fecha_actual.isoformat(),
                                "meal_type_id": meal_type_id,
                                "meal_type": meal_name,
                                "sector_id": conflict["sector_id"],
                                "sector_name": assigned_sector_name,
                                "request_id": conflict["order_id"],
                            },
                        )

        # En modificación, recuperar primero el orden original de incorporación y luego limpiar
        # viandas previas
        previous_order_map: dict[tuple[date, int], list[int]] = {}
        if is_update:
            for prev_req in RequestDetailRepository.get_by_order_id(order_id):
                previous_order_map.setdefault(
                    (prev_req.meal_date, prev_req.meal_type_id), []
                ).append(prev_req.personnel_id)
            RequestDetailRepository.delete_by_order_id(order_id)

        # Bloquear cupos en orden ascendente para prevenir bloqueos mutuos
        meal_type_ids_sorted = sorted(normalized_meal_data.keys())
        quota_limits = QuotaService.get_amounts_locked(sector_id, meal_type_ids_sorted)

        for m_id in meal_type_ids_sorted:
            if quota_limits.get(m_id, 0) <= 0:
                meal = MealTypeService.get(m_id)
                if meal is None:
                    raise OrderBadRequestError(
                        {"meal_type_id": f"El tipo de comida con ID {m_id} no existe."}
                    )
                sector = SectorService.find_by_id(sector_id)
                sector_name = sector.name if sector else f"ID {sector_id}"
                raise OrderBadRequestError(
                    f"No hay cupo configurado para la comida '{meal.type}' "
                    f"en el sector '{sector_name}'. "
                    "Configurá un cupo antes de realizar el pedido."
                )

        # Conteo acumulado de viandas regulares de otros pedidos
        existing_regular_counts = RequestDetailRepository.count_regular_grouped(
            sector_id=sector_id,
            meal_type_ids=meal_type_ids_sorted,
            start_date=start_date,
            end_date=end_date,
            exclude_order_id=order_id,
        )

        # Asignar viandas evaluando cupo disponible por fecha y comida respetando el orden de
        # incorporación
        current_regular_counts: dict[tuple[date, int], int] = dict(existing_regular_counts)
        requests_to_save = []

        for meal_type_id in meal_type_ids_sorted:
            person_ids = normalized_meal_data[meal_type_id]
            quota_limit = quota_limits[meal_type_id]

            for fecha_actual in fechas:
                key = (fecha_actual, meal_type_id)
                reg_count = current_regular_counts.get(key, 0)

                if is_update and key in previous_order_map:
                    prev_pids = previous_order_map[key]
                    incoming_set = set(person_ids)
                    kept_pids = [pid for pid in prev_pids if pid in incoming_set]
                    kept_set = set(kept_pids)
                    added_pids = [pid for pid in person_ids if pid not in kept_set]
                    ordered_person_ids = kept_pids + added_pids
                else:
                    ordered_person_ids = person_ids

                for p_id in ordered_person_ids:
                    if reg_count < quota_limit:
                        condition = "Regular"
                        reg_count += 1
                    else:
                        condition = "Excepcion"

                    p = personas_dict[p_id]
                    nueva_vianda = RequestDetail(
                        order_id=order_id,
                        personnel_id=p_id,
                        meal_date=fecha_actual,
                        condition=condition,
                        meal_type_id=meal_type_id,
                        menu_type_id=p.menu_type_id,
                    )
                    requests_to_save.append(nueva_vianda)

                current_regular_counts[key] = reg_count

        if not requests_to_save:
            raise OrderValidationError("No se generaron viandas para guardar.")

        # Sincronizar en base de datos dentro de la transacción
        try:
            RequestDetailRepository.save_all_with_flush(requests_to_save)
        except IntegrityError as exc:
            raise OrderConflictError(
                "Conflicto de concurrencia: una o más viandas ya fueron registradas por otra "
                "operación."
            ) from exc

        return requests_to_save

    @staticmethod
    def create_batch_requests(
        order_id: int, sector_id: int, start_date: date, end_date: date, meal_data: dict
    ) -> list[RequestDetail]:
        """Carga masiva de viandas al crear un nuevo pedido."""
        return RequestDetailService._save_order_requests(
            order_id=order_id,
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_data=meal_data,
            is_update=False,
        )

    @staticmethod
    def update_order_requests(
        order_id: int, sector_id: int, start_date: date, end_date: date, meal_data: dict
    ) -> list[RequestDetail]:
        """Reemplaza y recalcula el lote de viandas al modificar un pedido confirmado existente."""
        return RequestDetailService._save_order_requests(
            order_id=order_id,
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_data=meal_data,
            is_update=True,
        )
