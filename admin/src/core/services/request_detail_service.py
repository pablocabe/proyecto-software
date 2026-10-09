from datetime import date, timedelta
from sqlalchemy.exc import IntegrityError
from core.models.request_detail import RequestDetail
from core.services.personnel_service import PersonnelService
from core.repositories.request_detail_repository import RequestDetailRepository
from core.constants.personnel_types import PERSONNEL_TYPE_PERSONAL_FIJO

class RequestDetailService:
    """
    Servicio encargado de la lógica de negocio de las solicitudes de comida.
    """

    @staticmethod
    def create_request(order_id: int, personnel_id: int, meal_date, meal_type_id: int, menu_type_id: int, is_resident: bool = False):
        """
        Aplica las reglas de negocio y crea una solicitud.
        """
        # REGLA 1: Validar duplicados. 
        # (El DOMAIN.md dice: "No deberá registrarse más de una vez una misma solicitud...")
        if RequestDetailRepository.exists(personnel_id, meal_date, meal_type_id):
            raise ValueError(f"La persona (ID {personnel_id}) ya tiene un pedido para la comida (ID {meal_type_id}) en la fecha {meal_date}.")

        # REGLA 2: Lógica de Cupos (Determinar si es Regular o Excepción)
        # TODO: Consultar el QuotaRepository para ver si hay cupo disponible.
        # Por ahora, simulamos que todas entran como "Regular".
        condition = "Regular" 
        
        # 3. Crear el objeto con los datos validados
        new_request = RequestDetail(
            order_id=order_id,
            personnel_id=personnel_id,
            meal_date=meal_date,
            condition=condition,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id
        )

        # 4. Delegar la persistencia al repositorio
        return RequestDetailRepository.save(new_request)

    @staticmethod
    def create_batch_requests(order_id: int, sector_id: int, start_date: date, end_date: date, meal_data: dict):
        """
        Carga masiva de solicitudes (viandas) asociadas a un pedido existente.
        meal_data debe ser un diccionario: { meal_type_id: [personnel_id_1, personnel_id_2...] }
        """
        # 1. Extraer todos los IDs únicos de las personas seleccionadas
        all_person_ids = set()
        for p_list in meal_data.values():
            all_person_ids.update(p_list)
            
        if not all_person_ids:
            raise ValueError("No se seleccionó ninguna persona para el pedido.")
            
        # 2. Traemos las personas en 1 consulta a través de su Servicio
        personas_db = PersonnelService.get_by_ids(all_person_ids)
        
        personas_dict = {p.id: p for p in personas_db}
        
        if len(personas_dict) != len(all_person_ids):
            raise ValueError("Algunas de las personas seleccionadas no existen en la base de datos.")

        # Validaciones del dominio
        for p in personas_db:
            if not p.is_active:
                raise ValueError(f"La persona con ID {p.id} ({p.name} {p.last_name}) no está activa.")
            # Un Jefe de Servicio puede pedir viandas para Personal Fijo sólo si pertenece a su mismo sector
            if p.personnel_type.name == PERSONNEL_TYPE_PERSONAL_FIJO and p.sector_id != sector_id:
                raise ValueError(f"No se puede solicitar comida para Personal Fijo de otro sector (Persona ID: {p.id}).")

        # 3. Generar el rango de fechas
        delta = end_date - start_date
        fechas = [start_date + timedelta(days=i) for i in range(delta.days + 1)]

        requests_to_save = []
        
        # 4. Armar los objetos RequestDetail
        for meal_type_id_str, person_ids in meal_data.items():
            meal_type_id = int(meal_type_id_str)
            
            for fecha_actual in fechas:
                # TODO: Implementar lógica de cupos más adelante
                condition = "Regular"
                
                for p_id in person_ids:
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

        # 5. Inserción masiva e intercepción de duplicados
        try:
            RequestDetailRepository.save_all_with_flush(requests_to_save)
            return requests_to_save
        except IntegrityError:
            RequestDetailRepository.rollback()
            raise ValueError("Operación cancelada: Una o más personas seleccionadas ya tienen un menú registrado para esa comida y fecha.")
