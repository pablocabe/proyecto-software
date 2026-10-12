from datetime import date
from sqlalchemy import and_, func, tuple_
from sqlalchemy.exc import IntegrityError

from core.database import db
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
            raise ValueError(f"La persona (ID {personnel_id}) ya tiene un pedido para la comida (ID {meal_type_id}) en la fecha {meal_date}.")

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
    def create_batch_requests(order_id: int, sector_id: int, start_date: date, end_date: date, meal_data: dict) -> list[RequestDetail]:
        """
        Carga masiva y atómica de viandas asociadas a un pedido dentro de un rango de fechas.
        - Valida que el personal exista, esté activo y pertenezca al sector (si es Personal Fijo).
        - Omite automáticamente solicitudes duplicadas preexistentes en la base de datos.
        - Persiste en bloque mediante flush para ser confirmado por la transacción padre.
        """
        # Paso 1: Recolectar identificadores únicos del personal seleccionado
        all_person_ids = set()
        for p_list in meal_data.values():
            all_person_ids.update(p_list)
            
        if not all_person_ids:
            raise ValueError("No se seleccionó ninguna persona para el pedido.")
            
        # Paso 2: Consultar personas en una única consulta optimizada
        personas_db = PersonnelService.get_by_ids(all_person_ids)
        personas_dict = {p.id: p for p in personas_db}
        
        if len(personas_dict) != len(all_person_ids):
            raise ValueError("Algunas de las personas seleccionadas no existen en la base de datos.")

        # Paso 3: Validar reglas de dominio sobre el estado del personal y sector
        for p in personas_db:
            if not p.is_active:
                raise ValueError(f"La persona con ID {p.id} ({p.first_name} {p.last_name}) no está activa.")
            # Un Jefe de Servicio puede pedir viandas para Personal Fijo sólo si pertenece a su mismo sector
            if p.personnel_type.name == PERSONNEL_TYPE_PERSONAL_FIJO and p.sector_id != sector_id:
                raise ValueError(f"No se puede solicitar comida para Personal Fijo de otro sector (Persona ID: {p.id}).")
            # Un Residente con sector asignado sólo puede recibir viandas solicitadas por su sector asignado
            if p.personnel_type.name == PERSONNEL_TYPE_RESIDENTE and p.sector_id is not None and p.sector_id != sector_id:
                raise ValueError(f"No se puede solicitar comida para un Residente asignado a otro sector (Persona ID: {p.id}).")

        # Paso 4: Generar el rango de fechas entre inicio y fin usando helper de fechas
        fechas = generate_date_range(start_date, end_date)

        # Paso 5: Consultar solicitudes preexistentes para omitir duplicados
        existing_keys = set()
        existing_reqs = db.session.query(RequestDetail.personnel_id, RequestDetail.meal_date, RequestDetail.meal_type_id).filter(
            RequestDetail.personnel_id.in_(all_person_ids),
            RequestDetail.meal_date >= start_date,
            RequestDetail.meal_date <= end_date
        ).all()
        
        for req_p_id, req_date, req_meal_type_id in existing_reqs:
            existing_keys.add((req_p_id, req_date, req_meal_type_id))

        requests_to_save = []
        
        # Paso 6: Construir entidades RequestDetail evaluando cupo (Regular vs Excepcion)
        for meal_type_id_str, person_ids in meal_data.items():
            meal_type_id = int(meal_type_id_str)
            
            # Obtener el cupo configurado para este sector y tipo de comida
            quota = QuotaService.get_by_sector_and_meal(sector_id, meal_type_id)
            quota_limit = quota.amount if quota else 0
            
            for fecha_actual in fechas:
                # Contar cuántas viandas 'Regular' ya existen para este sector, comida y fecha (excluyendo el pedido actual si se edita)
                regular_count = (
                    db.session.query(func.count(RequestDetail.id))
                    .join(RequestDetail.order)
                    .filter(
                        RequestDetail.order.has(sector_id=sector_id),
                        RequestDetail.meal_date == fecha_actual,
                        RequestDetail.meal_type_id == meal_type_id,
                        RequestDetail.condition == "Regular",
                        RequestDetail.order_id != order_id,
                    )
                    .scalar()
                    or 0
                )
                
                for p_id in person_ids:
                    if (p_id, fecha_actual, meal_type_id) in existing_keys:
                        continue
                    
                    # Si aún no se superó el límite de comensales del cupo, es Regular; sino Excepción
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
            raise ValueError("Todas las viandas seleccionadas ya estaban cargadas en el sistema para estas fechas.")

        # Paso 7: Enviar lote a Postgres con flush para sincronizar IDs dentro de la transacción
        RequestDetailRepository.save_all_with_flush(requests_to_save)
        return requests_to_save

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


