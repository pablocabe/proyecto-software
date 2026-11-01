"""DTOs y validaciones para el módulo de entregas (Sector Comedor)."""

from datetime import date
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator
from pydantic_core import PydanticCustomError


class DeliveryCreateDTO(BaseModel):
    """Payload para registrar una entrega en el Sector Comedor (POST /api/deliveries).

    Reglas Etapa 2:
    - El tipo de menú enviado por el cliente se ignora (lo define la solicitud autorizada).
    - Si el retiro incluye una sola persona, esa persona es el responsable por defecto.
    - Si incluye más de una persona, el responsable es obligatorio: puede ser el `person_id`
      de una de las personas incluidas (`pickup_person_id`) o un tercero con DNI válido
      (7 u 8 dígitos numéricos) y nombre y apellido (`pickup_dni` + `pickup_person`).
    """

    pickup_person: str | None = Field(
        default=None,
        max_length=100,
        description="Nombre y apellido del responsable del retiro (si es un tercero o texto)",
    )
    pickup_person_id: int | None = Field(
        default=None,
        gt=0,
        description="ID de la persona incluida en el retiro designada como responsable",
    )
    pickup_dni: str | None = Field(
        default=None,
        description="DNI del tercero responsable del retiro (7 u 8 dígitos numéricos)",
    )
    request_detail_ids: list[int] | None = Field(
        default=None,
        description="Lista de IDs de RequestDetail a entregar",
    )
    person_ids: list[int] | None = Field(
        default=None,
        description="Lista de IDs de personas para las que se retira",
    )
    meal_type_id: int | None = Field(
        default=None,
        description="Tipo de comida (requerido si se usa person_ids)",
    )
    meal_date: date | None = Field(
        default=None,
        description="Fecha de la comida a entregar (default hoy)",
    )

    @model_validator(mode="before")
    @classmethod
    def normalize_input(cls, data: Any) -> Any:
        """Normaliza las variantes de responsable del retiro y listas de personas/solicitudes."""
        if not isinstance(data, dict):
            return data

        normalized = dict(data)

        # Compatibilidad si envían "delivered_to_name"
        if "pickup_person" not in normalized and "delivered_to_name" in normalized:
            normalized["pickup_person"] = normalized["delivered_to_name"]

        raw_pickup = normalized.get("pickup_person")
        if isinstance(raw_pickup, int) and not isinstance(raw_pickup, bool):
            normalized["pickup_person_id"] = raw_pickup
            normalized["pickup_person"] = None
        elif isinstance(raw_pickup, dict):
            pid = raw_pickup.get("person_id") or raw_pickup.get("id")
            if pid is not None:
                normalized["pickup_person_id"] = pid
                normalized["pickup_person"] = None
            else:
                normalized["pickup_dni"] = raw_pickup.get("dni")
                full_name = raw_pickup.get("name")
                if not full_name:
                    first = (raw_pickup.get("first_name") or "").strip()
                    last = (raw_pickup.get("last_name") or "").strip()
                    full_name = f"{first} {last}".strip() or None
                normalized["pickup_person"] = full_name

        if "request_detail_ids" not in normalized and isinstance(
            normalized.get("items"), list
        ):
            normalized["request_detail_ids"] = normalized["items"]
        if "person_ids" not in normalized and isinstance(
            normalized.get("personas"), list
        ):
            normalized["person_ids"] = normalized["personas"]

        return normalized

    @field_validator("pickup_person")
    @classmethod
    def validate_pickup_person(cls, v: str | None) -> str | None:
        """Limpia espacios del nombre del responsable."""
        if v is None:
            return None
        cleaned = v.strip()
        return cleaned or None

    @field_validator("pickup_dni", mode="before")
    @classmethod
    def strip_pickup_dni(cls, v: Any) -> str | None:
        """Normaliza el DNI a string sin espacios."""
        if v is None:
            return None
        cleaned = str(v).strip()
        return cleaned or None

    @field_validator("pickup_dni")
    @classmethod
    def validate_pickup_dni(cls, v: str | None) -> str | None:
        """Exige que el DNI del tercero tenga 7 u 8 dígitos numéricos."""
        if v is None:
            return None
        if not v.isdigit() or not 7 <= len(v) <= 8:
            raise PydanticCustomError(
                "dni_digits",
                "Pickup DNI must have 7 or 8 digits",
            )
        return v

    @model_validator(mode="after")
    def validate_payload(self) -> "DeliveryCreateDTO":
        """Valida en Capa 1 las listas de entrega y las reglas de forma del responsable del retiro."""
        has_requests = bool(self.request_detail_ids and len(self.request_detail_ids) > 0)
        has_persons = bool(self.person_ids and len(self.person_ids) > 0)

        if not has_requests and not has_persons:
            raise PydanticCustomError(
                "delivery_targets_required",
                "Must provide request_detail_ids or person_ids",
            )

        if has_persons and not self.meal_type_id:
            raise PydanticCustomError(
                "meal_type_required",
                "meal_type_id is required when person_ids is provided",
            )

        if self.pickup_dni and not self.pickup_person:
            raise PydanticCustomError(
                "pickup_name_required",
                "pickup_person is required when pickup_dni is provided",
            )

        unique_persons = (
            list(dict.fromkeys(self.person_ids)) if self.person_ids else []
        )
        unique_requests = (
            list(dict.fromkeys(self.request_detail_ids))
            if self.request_detail_ids
            else []
        )
        if self.person_ids is not None:
            self.person_ids = unique_persons
        if self.request_detail_ids is not None:
            self.request_detail_ids = unique_requests

        has_pickup = bool(self.pickup_person_id is not None or self.pickup_person)

        if unique_persons:
            if (
                self.pickup_person_id is not None
                and self.pickup_person_id not in unique_persons
            ):
                raise PydanticCustomError(
                    "pickup_not_in_persons",
                    "pickup_person_id must be one of the person_ids in the delivery",
                )
            if len(unique_persons) == 1 and not has_pickup:
                self.pickup_person_id = unique_persons[0]
            elif len(unique_persons) > 1 and not has_pickup:
                raise PydanticCustomError(
                    "pickup_required",
                    "Pickup person is required when delivery includes more than one person",
                )
        elif len(unique_requests) > 1 and not has_pickup:
            raise PydanticCustomError(
                "pickup_required",
                "Pickup person is required when delivery includes more than one person",
            )

        return self
