"""DTO de alta y edición de sectores."""

import re
from typing import Annotated

from pydantic import BaseModel, Field, field_validator
from pydantic_core import PydanticCustomError

# Letras, números y los signos de los nombres del hospital: espacio, punto,
# coma, guion, apóstrofe y paréntesis. Tiene que haber al menos una letra o un dígito.
_NAME_PATTERN = re.compile(
    r"^(?=.*[0-9A-Za-zÁÉÍÓÚÜÑáéíóúüñ])[0-9A-Za-zÁÉÍÓÚÜÑáéíóúüñ .,'()\-]+$"
)


class SectorFormDTO(BaseModel):
    """Datos de alta o edición de un sector, como llegan del formulario.

    El alta y la edición piden los mismos campos. Las fechas las completa la
    base. Los jefes pueden no venir: asociarlos está permitido, no es obligatorio.

    Acá no hay consultas. El nombre repetido, que cada id sea un Jefe de
    Servicio, que no pertenezca a otro sector y si el sector se puede borrar
    se resuelven más adelante en el servicio (las consultas van al repositorio).
    """

    name: str = Field(min_length=1, max_length=50)
    description: str = Field(min_length=1, max_length=100)
    is_active: bool
    chief_ids: list[Annotated[int, Field(gt=0)]] = Field(default_factory=list)

    @field_validator("name", "description", mode="before")
    @classmethod
    def strip_text(cls, value: object) -> object:
        """Saca espacios de más antes de medir el largo."""
        if isinstance(value, str):
            return " ".join(value.split())
        return value

    @field_validator("name")
    @classmethod
    def name_characters(cls, value: str) -> str:
        """Acepta el texto de un sector. Rechaza símbolos que no son parte del nombre."""
        if not _NAME_PATTERN.match(value):
            raise PydanticCustomError("name_format", "Sector name contains invalid characters")
        return value

    @field_validator("is_active", mode="before")
    @classmethod
    def parse_is_active(cls, value: object) -> object:
        """Acepta el Sí/No del select, que llega como texto."""
        if not isinstance(value, str):
            return value
        normalized = value.strip().lower()
        if normalized in {"1", "true", "si", "sí", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off"}:
            return False
        return value

    @field_validator("chief_ids", mode="before")
    @classmethod
    def empty_chiefs_are_list(cls, value: object) -> object:
        """Un select puede no venir, traer un id o traer varios."""
        if value is None:
            return []
        items = [value] if isinstance(value, (str, int)) else value
        if not isinstance(items, list):
            return value
        cleaned: list[object] = []
        for item in items:
            if isinstance(item, str):
                item = item.strip()
                if not item:
                    continue
            cleaned.append(item)
        return cleaned

    @field_validator("chief_ids")
    @classmethod
    def unique_chiefs(cls, value: list[int]) -> list[int]:
        """El mismo jefe dos veces en el formulario cuenta como uno."""
        unique: list[int] = []
        for chief_id in value:
            if chief_id not in unique:
                unique.append(chief_id)
        return unique
