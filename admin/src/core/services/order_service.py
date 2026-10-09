from datetime import date

from core.models.order import Order
from core.repositories.order_repository import OrderRepository
from core.services.user_service import UserService
from core.services.sector_service import SectorService
from core.services.role_service import RoleService
from core.services.request_detail_service import RequestDetailService
from core.constants.roles import ROLE_JEFE_DE_SERVICIO
from core.validators.order_validator import OrderCreateDTO


class OrderValidationError(Exception):
    """Errores de negocio/capa 2 para Order. `errors` es campo -> código en inglés."""
    def __init__(self, errors: dict[str, str]) -> None:
        self.errors = errors
        super().__init__(errors)


class OrderService:
    """
    Servicio encargado de la lógica de negocio de los Pedidos (Orders).
    """

    @staticmethod
    def create_order(dto: OrderCreateDTO) -> Order:
        """
        Aplica las reglas de negocio y crea un Pedido.
        Devuelve la instancia de Order creada y sincronizada (flush)
        para poder usar su 'id' en los detalles.
        """
        errors = OrderService._validate_references(dto.service_chief_id, dto.sector_id)
        if errors:
            raise OrderValidationError(errors)
            
        # Check if order already exists for this sector and load_date
        if OrderRepository.exists_for_sector_and_date(dto.sector_id, dto.load_date):
            raise OrderValidationError({"general": "Ya existe un pedido cargado para este sector en la fecha indicada."})
        
        new_order = Order(
            load_date=dto.load_date,
            service_chief_id=dto.service_chief_id,
            sector_id=dto.sector_id
        )

        return OrderRepository.save_with_flush(new_order)

    @staticmethod
    def create_full_order(order_dto: OrderCreateDTO, start_date: date, end_date: date, meal_data: dict) -> Order:
        """
        Servicio orquestador: Crea el Pedido y todos sus Detalles de Solicitud asociados.
        Asegura que TODO se guarde junto (commit) o nada se guarde (rollback).
        """
        try:
            # 1. Creamos el pedido y obtenemos su ID (flush)
            new_order = OrderService.create_order(order_dto)
            
            # 2. Creamos todas las viandas con ese ID de pedido (flush)
            RequestDetailService.create_batch_requests(
                order_id=new_order.id,
                sector_id=new_order.sector_id,
                start_date=start_date,
                end_date=end_date,
                meal_data=meal_data
            )
            
            # 3. Si ambos pasos salieron bien, confirmamos la transacción
            OrderRepository.commit()
            return new_order
            
        except Exception:
            # Si hay CUALQUIER error (validaciones, BD, duplicados), revertimos todo
            OrderRepository.rollback()
            raise

    @staticmethod
    def _validate_references(service_chief_id: int, sector_id: int) -> dict[str, str]:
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

