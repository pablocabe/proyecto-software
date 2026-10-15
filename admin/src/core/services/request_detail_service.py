"""Servicio de lógica de negocio de solicitudes de viandas."""

from datetime import date
from sqlalchemy import and_, func, tuple_
from sqlalchemy.exc import IntegrityError

from core.database import db
from core.exceptions.order import OrderConflictError, OrderValidationError
from core.models.order import Order
from core.models.request_detail import RequestDetail
from core.services.personnel_service import PersonnelService
from core.services.quota_service import QuotaService
from core.repositories.request_detail_repository import RequestDetailRepository
from core.constants.personnel_types import (
    PERSONNEL_TYPE_PERSONAL_FIJO,
    PERSONNEL_TYPE_RESIDENTE,
)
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
    def find_by_person_date_meal(personnel_id: int, meal_date: date, meal_type_id: int) -> RequestDetail | None:
        """Busca una vianda por persona, fecha y comida a través de su repositorio."""
        return RequestDetailRepository.find_by_person_date_meal(personnel_id, meal_date, meal_type_id)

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
    def create_request(order_id: int, personnel_id: int, meal_date: date, meal_type_id: int, menu_type_id: int, is_resident: bool = False) -> RequestDetail:
        """
        Valida las reglas de negocio y persiste una solicitud de vianda individual.
        - Regla 1: Previene registros duplicados para una misma persona, fecha y tipo de comida.
        - Regla 2: Asigna condición 'Regular' por defecto.
        """
        if RequestDetailRepository.exists(personnel_id, meal_date, meal_type_id):
            raise OrderConflictError(f"La persona (ID {personnel_id}) ya tiene un pedido para la comida (ID {meal_type_id}) en la fecha {meal_date}.")

        condition = "Regular" 
        
        new_request = RequestDetail(
            order_id=order_id,
            personnel_id=personnel_id,
            meal_date=meal_date,
            condition=condition,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id
        )

        return RequestDetailRepository.save(new_request)

    @staticmethod
    def _save_order_requests(
        order_id: int,
        sector_id: int,
        start_date: date,
        end_date: date,
        meal_data: dict,
        is_update: bool = False
    ) -> list[RequestDetail]:
        """
        Lógica unificada para procesar viandas de un pedido (creación o modificación).
        - Valida personal: existencia, activo y pertenencia al sector.
        - Rechaza duplicados preexistentes en otros pedidos con OrderConflictError (HTTP 409).
        - Si es modificación (is_update=True), elimina previamente las viandas del order_id.
        - Recalcula la condición Regular / Excepción evaluando el cupo vigente del sector y
          contando las viandas regulares de otros pedidos en la misma fecha y comida.
        - Persiste el lote con flush dentro de la transacción padre.
        """
        # Paso 1: Recolectar identificadores únicos del personal
        all_person_ids = set()
        for p_list in meal_data.values():
            if isinstance(p_list, (list, tuple, set)):
                for raw_p_id in p_list:
                    try:
                        all_person_ids.add(int(raw_p_id))
                    except (ValueError, TypeError):
                        pass

        if not all_person_ids:
            raise OrderValidationError("No se seleccionó ninguna persona para el pedido.")

        # Paso 2: Validar personas en la base de datos
        personas_db = PersonnelService.get_by_ids(all_person_ids)
        personas_dict = {p.id: p for p in personas_db}

        if len(personas_dict) != len(all_person_ids):
            raise OrderValidationError("Algunas de las personas seleccionadas no existen en la base de datos.")

        # Paso 3: Validar reglas de dominio sobre estado del personal y sector
        for p in personas_db:
            if not p.is_active:
                raise OrderValidationError(f"La persona con ID {p.id} ({p.first_name} {p.last_name}) no está activa.")
            if p.personnel_type.name == PERSONNEL_TYPE_PERSONAL_FIJO and p.sector_id != sector_id:
                raise OrderValidationError(f"No se puede solicitar comida para Personal Fijo de otro sector (Persona ID: {p.id}).")
            if p.personnel_type.name == PERSONNEL_TYPE_RESIDENTE and p.sector_id is not None and p.sector_id != sector_id:
                raise OrderValidationError(f"No se puede solicitar comida para un Residente asignado a otro sector (Persona ID: {p.id}).")

        # Paso 4: Rango de fechas
        if start_date > end_date:
            raise OrderValidationError("La fecha de inicio no puede ser posterior a la fecha de fin.")
        fechas = generate_date_range(start_date, end_date)

        # Paso 5: Verificar colisiones de viandas en otros pedidos (HTTP 409)
        query = db.session.query(
            RequestDetail.personnel_id, RequestDetail.meal_date, RequestDetail.meal_type_id
        ).filter(
            RequestDetail.personnel_id.in_(all_person_ids),
            RequestDetail.meal_date >= start_date,
            RequestDetail.meal_date <= end_date,
        )
        if is_update:
            query = query.filter(RequestDetail.order_id != order_id)
        existing_other_reqs = query.all()
        other_keys = {(r[0], r[1], r[2]) for r in existing_other_reqs}

        for meal_type_id_str, person_ids in meal_data.items():
            meal_type_id = int(meal_type_id_str)
            for fecha_actual in fechas:
                for raw_p_id in person_ids:
                    p_id = int(raw_p_id)
                    if (p_id, fecha_actual, meal_type_id) in other_keys:
                        p = personas_dict.get(p_id)
                        p_name = f"{p.first_name} {p.last_name}" if p else f"ID {p_id}"
                        raise OrderConflictError(
                            f"La persona {p_name} ya tiene una vianda asignada para la fecha {fecha_actual} y comida {meal_type_id}."
                        )

        # Paso 6: Si es modificación, limpiar las viandas anteriores de este pedido
        if is_update:
            RequestDetailRepository.delete_by_order_id(order_id)

        # Paso 7: Construir entidades RequestDetail recalculando Regular vs Excepción
        requests_to_save = []
        for meal_type_id_str, person_ids in meal_data.items():
            meal_type_id = int(meal_type_id_str)
            quota = QuotaService.get_by_sector_and_meal(sector_id, meal_type_id)
            quota_limit = quota.amount if quota else 0

            for fecha_actual in fechas:
                # Contar viandas 'Regular' de OTROS pedidos en este sector para la fecha y comida
                regular_count = (
                    db.session.query(func.count(RequestDetail.id))
                    .join(Order, RequestDetail.order_id == Order.id)
                    .filter(
                        Order.sector_id == sector_id,
                        RequestDetail.meal_date == fecha_actual,
                        RequestDetail.meal_type_id == meal_type_id,
                        RequestDetail.condition == "Regular",
                        RequestDetail.order_id != order_id,
                    )
                    .scalar()
                    or 0
                )

                seen_in_meal = set()
                for raw_p_id in person_ids:
                    p_id = int(raw_p_id)
                    if p_id in seen_in_meal:
                        continue
                    seen_in_meal.add(p_id)

                    if quota_limit > 0 and regular_count < quota_limit:
                        condition = "Regular"
                        regular_count += 1
                    else:
                        condition = "Excepcion"

                    p = personas_dict[p_id]
                    nueva_vianda = RequestDetail(
                        order_id=order_id,
                        personnel_id=p_id,
                        meal_date=fecha_actual,
                        condition=condition,
                        meal_type_id=meal_type_id,
                        menu_type_id=p.menu_type_id
                    )
                    requests_to_save.append(nueva_vianda)

        if not requests_to_save:
            raise OrderValidationError("No se generaron viandas para guardar.")

        # Paso 8: Enviar lote a Postgres con flush para sincronizar IDs dentro de la transacción
        RequestDetailRepository.save_all_with_flush(requests_to_save)
        return requests_to_save

    @staticmethod
    def create_batch_requests(order_id: int, sector_id: int, start_date: date, end_date: date, meal_data: dict) -> list[RequestDetail]:
        """Carga masiva de viandas al crear un nuevo pedido."""
        return RequestDetailService._save_order_requests(
            order_id=order_id,
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_data=meal_data,
            is_update=False
        )

    @staticmethod
    def update_order_requests(order_id: int, sector_id: int, start_date: date, end_date: date, meal_data: dict) -> list[RequestDetail]:
        """Reemplaza y recalcula el lote de viandas al modificar un pedido confirmado existente."""
        return RequestDetailService._save_order_requests(
            order_id=order_id,
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_data=meal_data,
            is_update=True
        )

    @staticmethod
    def get_sector_current_meals(
        sector_id: int,
        filter_type: str = "current",
        custom_date: date | None = None
    ) -> list[RequestDetail]:
        """
        Obtiene las viandas asignadas al personal de un sector según el filtro indicado:
        - 'current': desde la fecha de hoy en adelante (vigentes).
        - 'today': exclusivamente la fecha de hoy.
        - 'all': todo el historial sin filtro de fecha.
        - 'custom': una fecha específica provista en custom_date.
        """
        today = date.today()
        if custom_date:
            return RequestDetailRepository.get_meals_by_sector(sector_id, specific_date=custom_date)
        elif filter_type == "today":
            return RequestDetailRepository.get_meals_by_sector(sector_id, specific_date=today)
        elif filter_type == "all":
            return RequestDetailRepository.get_meals_by_sector(sector_id)
        else:
            return RequestDetailRepository.get_meals_by_sector(sector_id, date_from=today)


