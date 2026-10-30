"""DTOs de autorización de pedidos y viandas."""

from datetime import datetime
from typing import Any
from pydantic import BaseModel, Field, field_validator, model_validator

from core.constants.authorizations import (
    AUTHORIZATION_STATUS_AUTORIZADA,
    AUTHORIZATION_STATUS_RECHAZADA,
    AUTHORIZATION_STATUSES,
)
from core.utils.dates import parse_iso_datetime


class AuthorizationItemDTO(BaseModel):
    """DTO para la decisión de autorización de una vianda nominada (RequestDetail).

    Permite enviar tanto 'status' ("Autorizada" / "Rechazada") como un booleano 'is_authorized'.
    """

    request_detail_id: int = Field(gt=0, description="ID de la solicitud / vianda individual")
    status: str | None = Field(default=None, description="Estado de la autorización: 'Autorizada' o 'Rechazada'")
    is_authorized: bool | None = Field(default=None, description="Alternativa booleana para conveniencia de frontend")

    @model_validator(mode="before")
    @classmethod
    def resolve_status(cls, data: Any) -> Any:
        """Deriva y normaliza `status` a partir de `is_authorized` o del texto recibido."""
        if isinstance(data, dict):
            status = data.get("status")
            is_authorized = data.get("is_authorized")
            if status is None and is_authorized is not None:
                data["status"] = (
                    AUTHORIZATION_STATUS_AUTORIZADA
                    if is_authorized
                    else AUTHORIZATION_STATUS_RECHAZADA
                )
            elif status is not None and isinstance(status, str):
                # Normalizar capitalización si viene en minúsculas
                st_clean = status.strip().capitalize()
                if st_clean in ("Autorizada", "Autorizado"):
                    data["status"] = AUTHORIZATION_STATUS_AUTORIZADA
                elif st_clean in ("Rechazada", "Rechazado"):
                    data["status"] = AUTHORIZATION_STATUS_RECHAZADA
        return data

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str | None) -> str:
        """Verifica que el estado sea uno de los permitidos."""
        if not value or value not in AUTHORIZATION_STATUSES:
            raise ValueError(
                f"El estado debe ser uno de los permitidos: {', '.join(AUTHORIZATION_STATUSES)}"
            )
        return value


class OrderAuthorizationDTO(BaseModel):
    """DTO para el payload de autorización de un pedido."""

    authorizations: list[AuthorizationItemDTO] = Field(
        ...,
        min_length=1,
        description="Lista de decisiones de autorización para las viandas del pedido",
    )
    updated_at: datetime | None = Field(
        default=None,
        description="Marca de tiempo ISO de la última modificación del pedido (concurrencia optimista)",
    )

    @field_validator("updated_at", mode="before")
    @classmethod
    def validate_updated_at(cls, value: Any) -> datetime | None:
        """Parsea y normaliza `updated_at` a UTC empleando el servicio de fechas."""
        if value is None:
            return None
        return parse_iso_datetime(value)


class OrderRejectDTO(BaseModel):
    """DTO para el rechazo de un pedido completo con motivo obligatorio."""

    reason: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Motivo obligatorio del rechazo para trazabilidad",
    )

    @field_validator("reason")
    @classmethod
    def validate_reason_not_blank(cls, value: str) -> str:
        """Garantiza que el motivo no sea una cadena en blanco."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("El motivo del rechazo es obligatorio y no puede estar vacío.")
        return cleaned



