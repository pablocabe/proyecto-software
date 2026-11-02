"""DTOs de autenticación (capa 1: forma del envío)."""

from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator
from pydantic_core import PydanticCustomError

from core.utils.hashing import BCRYPT_MAX_PASSWORD_BYTES, fits_bcrypt_password
from core.validators.email import assert_email_format, normalize_email


class LoginDTO(BaseModel):
    """Email y contraseña del formulario de login."""

    email: str = Field(min_length=1, max_length=100)
    password: str

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email_field(cls, value: object) -> object:
        """Normaliza el email antes de validarlo."""
        return normalize_email(value)

    @field_validator("email")
    @classmethod
    def email_format(cls, value: str) -> str:
        """Valida el formato del email."""
        return assert_email_format(value)

    @field_validator("password", mode="before")
    @classmethod
    def require_password(cls, value: object) -> object:
        """Exige que la contraseña sea un texto no vacío."""
        if not isinstance(value, str) or value == "":
            raise PydanticCustomError("password_required", "Password required")
        return value


class GoogleLoginDTO(BaseModel):
    """ID token de Google Identity Services para POST /api/auth/google."""

    id_token: str = Field(min_length=1)

    @model_validator(mode="before")
    @classmethod
    def extract_token_field(cls, data: Any) -> Any:
        """Acepta 'id_token' o 'credential' en el cuerpo JSON."""
        if isinstance(data, dict):
            if "id_token" not in data and "credential" in data:
                data = dict(data)
                data["id_token"] = data["credential"]
        return data

    @field_validator("id_token", mode="before")
    @classmethod
    def require_id_token(cls, value: object) -> str:
        """Exige que el ID token sea un texto no vacío."""
        if not isinstance(value, str) or not value.strip():
            raise PydanticCustomError("id_token_required", "El ID token es obligatorio.")
        return value.strip()

    @field_validator("password")
    @classmethod
    def password_bcrypt_limit(cls, value: str) -> str:
        """Rechaza claves que superan el tope de 72 bytes de bcrypt."""
        if not fits_bcrypt_password(value):
            raise PydanticCustomError(
                "password_too_long",
                f"Password exceeds bcrypt {BCRYPT_MAX_PASSWORD_BYTES}-byte limit",
            )
        return value
