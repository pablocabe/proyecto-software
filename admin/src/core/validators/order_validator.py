"""DTO de creación de pedidos."""

from datetime import date
from pydantic import BaseModel, Field

class OrderCreateDTO(BaseModel):
    """
    Datos validados para la creación de un Pedido (Order).
    Garantiza que los tipos y rangos de datos sean correctos antes de
    llegar al servicio.
    """
    service_chief_id: int = Field(gt=0, description="El ID del Jefe de Servicio que realiza el pedido.")
    sector_id: int = Field(gt=0, description="El ID del Sector para el cual se realiza el pedido.")
    load_date: date = Field(description="La fecha de creación del pedido.")

