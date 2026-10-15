"""DTOs y validaciones para el módulo de entregas (Sector Comedor)."""

from datetime import date
from typing import Any
from pydantic import BaseModel, Field, field_validator, model_validator


class DeliveryCreateDTO(BaseModel):
    """Payload para registrar una entrega en el Sector Comedor (POST /api/deliveries).

    Acepta tanto una lista de IDs de viandas/solicitudes (`request_detail_ids`)
    como personas (`person_ids`) junto con `meal_type_id` y `meal_date`.
    """

    pickup_person: str = Field(..., min_length=1, max_length=100, description="Responsable físico del retiro")
    request_detail_ids: list[int] | None = Field(default=None, description="Lista de IDs de RequestDetail a entregar")
    person_ids: list[int] | None = Field(default=None, description="Lista de IDs de personas para las que se retira")
    meal_type_id: int | None = Field(default=None, description="Tipo de comida (requerido si se usa person_ids)")
    meal_date: date | None = Field(default=None, description="Fecha de la comida a entregar (default hoy)")

    @field_validator("pickup_person")
    @classmethod
    def validate_pickup_person(cls, v: str) -> str:
        """Quita espacios y rechaza un responsable de retiro vacío."""
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("El responsable del retiro no puede estar vacío.")
        return cleaned

    @model_validator(mode="before")
    @classmethod
    def check_items(cls, data: Any) -> Any:
        """Acepta nombres alternativos de campos (`delivered_to_name`, `items`, `personas`)."""
        if isinstance(data, dict):
            # Compatibilidad si envían "delivered_to_name" en vez de "pickup_person"
            if "pickup_person" not in data and "delivered_to_name" in data:
                data["pickup_person"] = data["delivered_to_name"]
            # Compatibilidad si envían "items" o "personas"
            if "request_detail_ids" not in data and "items" in data and isinstance(data["items"], list):
                data["request_detail_ids"] = data["items"]
            if "person_ids" not in data and "personas" in data and isinstance(data["personas"], list):
                data["person_ids"] = data["personas"]
        return data

    @model_validator(mode="after")
    def validate_payload(self) -> "DeliveryCreateDTO":
        """Exige al menos una solicitud o persona, y `meal_type_id` si hay personas."""
        has_requests = bool(self.request_detail_ids and len(self.request_detail_ids) > 0)
        has_persons = bool(self.person_ids and len(self.person_ids) > 0)

        if not has_requests and not has_persons:
            raise ValueError("Debe especificar al menos una solicitud ('request_detail_ids') o persona ('person_ids') a entregar.")

        if has_persons and not self.meal_type_id:
            raise ValueError("Al especificar 'person_ids' debe indicar el 'meal_type_id'.")

        return self

