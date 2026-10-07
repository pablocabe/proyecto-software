from core.repositories.request_detail_repository import RequestDetailRepository
from core.models.request_detail import RequestDetail

class RequestDetailService:
    """
    Servicio para la entidad RequestDetail (Solicitud).
    Maneja la lógica de negocio y validaciones antes de persistir.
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
