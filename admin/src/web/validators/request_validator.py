"""Esquemas de validación para solicitudes."""

from pydantic import BaseModel
from datetime import date


class CreateRequestSchema(BaseModel):
    """
    Esquema de validación para la creación de una solicitud (RequestDetail).
    Pydantic se asegura de que todos los campos requeridos estén presentes
    y que los tipos de datos sean los correctos antes de llegar al servicio.
    """

    order_id: int
    personnel_id: int
    meal_type_id: int
    menu_type_id: int
    meal_date: date
