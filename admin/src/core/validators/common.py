"""Validadores y helpers comunes para DTOs Pydantic v2."""

from pydantic_core import PydanticCustomError


def clean_strip_str(value: object) -> object:
    """Elimina espacios en blanco de los extremos si el valor es string; de lo contrario lo retorna
    intacto."""
    if isinstance(value, str):
        return value.strip()
    return value


def validate_dni_digits(value: str, error_msg: str = "DNI must have 7 or 8 digits") -> str:
    """Valida que el DNI contenga exactamente 7 u 8 dígitos numéricos."""
    if not value.isdigit() or not 7 <= len(value) <= 8:
        raise PydanticCustomError("dni_digits", error_msg)
    return value
