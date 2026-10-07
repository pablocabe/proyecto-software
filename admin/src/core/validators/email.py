"""Reglas compartidas de email entre LoginDTO y UserFormDTO (capa 1)."""

import re

from pydantic_core import PydanticCustomError

# Formato mínimo: texto, una @, y un dominio con al menos un punto. Sin espacios.
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def normalize_email(value: object) -> object:
    """Recorta el email y lo pasa a minúsculas.

    Admin@Hospital.com y admin@hospital.com quedan iguales.
    """
    if isinstance(value, str):
        return value.strip().lower()
    return value


def assert_email_format(value: str) -> str:
    """Rechaza un email que no tiene el formato mínimo."""
    if not _EMAIL_PATTERN.match(value):
        raise PydanticCustomError("email_format", "Invalid email format")
    return value
