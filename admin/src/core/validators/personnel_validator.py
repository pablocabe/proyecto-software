"""DTO de alta y edición de personal."""

import re

from pydantic import BaseModel, Field, field_validator
from pydantic_core import PydanticCustomError

# Letras, incluidas tildes y ñ. Un espacio, un guion o un apóstrofe solo entre palabras.
_NAME_PATTERN = re.compile(r"^[^\W\d_]+(?:[ '\-][^\W\d_]+)*$")


class PersonnelFormDTO(BaseModel):
    """Datos de alta o edición de una persona, como llegan del formulario o de una fila del CSV.

    El alta y la edición piden los mismos campos. Las fechas las completa la
    base. El sector puede venir vacío: un residente no lo tiene. Si el tipo es
    Personal fijo, el sector obligatorio se resuelve en el servicio, porque
    hay que leer el tipo.

    Acá no hay consultas. El DNI repetido, que el tipo de personal y el menú
    existan, y que el sector exista, también quedan en el servicio (las
    consultas van al repositorio).
    """

    first_name: str = Field(min_length=1, max_length=50)
    last_name: str = Field(min_length=1, max_length=50)
    dni: str
    personnel_type_id: int = Field(gt=0)
    sector_id: int | None = Field(default=None, gt=0)
    menu_type_id: int = Field(gt=0)
    is_active: bool = Field(default=True)

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        """Saca espacios de más antes de medir el largo y revisar las letras."""
        if isinstance(value, str):
            return " ".join(value.split())
        return value

    @field_validator("first_name", "last_name")
    @classmethod
    def name_characters(cls, value: str) -> str:
        """Acepta letras, espacios, guion y apóstrofe. Rechaza números y símbolos."""
        if not _NAME_PATTERN.match(value):
            raise PydanticCustomError("name_format", "Name contains invalid characters")
        return value

    @field_validator("dni", mode="before")
    @classmethod
    def strip_dni(cls, value: object) -> object:
        """Saca espacios de los costados. El DNI sigue siendo texto."""
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("dni")
    @classmethod
    def dni_digits(cls, value: str) -> str:
        """Exige 7 u 8 dígitos, sin puntos.

        Se deja como texto: pasarlo a int borraría un cero a la izquierda.
        El tope de 8 es el String(8) de la columna.
        """
        if not value.isdigit() or not 7 <= len(value) <= 8:
            raise PydanticCustomError("dni_digits", "DNI must have 7 or 8 digits")
        return value

    @field_validator("sector_id", mode="before")
    @classmethod
    def empty_sector_is_none(cls, value: object) -> object:
        """Un select vacío llega como "". Para este campo, vacío es None."""
        if isinstance(value, str) and not value.strip():
            return None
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
