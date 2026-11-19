"""Excepciones del módulo de entregas (Sector Comedor)."""

from typing import Any

from core.exceptions.base import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)


class DeliveryValidationError(ValidationError):
    """Errores de validación de negocio / datos inválidos (HTTP 422)."""

    status_code: int = 422

    def __init__(self, errors: dict[str, str] | str, status_code: int = 422) -> None:
        """Inicializa con mapa de errores y status HTTP (422 por defecto)."""
        super().__init__(errors)
        self.status_code = status_code


class DeliveryBadRequestError(DeliveryValidationError):
    """Casos de negocio que el enunciado marca como HTTP 400.

    Ej.: persona sin autorización vigente para esa comida y fecha
    (``POST /api/deliveries``).
    """

    def __init__(self, errors: dict[str, str] | str) -> None:
        """Delega en DeliveryValidationError con status_code=400."""
        super().__init__(errors, status_code=400)


class DeliveryNotFoundError(NotFoundError):
    """Recurso no encontrado (HTTP 404)."""

    def __init__(self, message: str = "Entrega no encontrada.") -> None:
        """Inicializa con el mensaje (default: entrega no encontrada)."""
        super().__init__(message)


class DeliveryConflictError(ConflictError):
    """Conflicto: la comida ya fue entregada previamente (HTTP 409)."""

    def __init__(self, message: str, fields: dict[str, list[Any]] | None = None) -> None:
        """Propaga el mensaje de conflicto y opcionalmente campos estructurados."""
        super().__init__(message)
        self.fields = fields


class DeliveryForbiddenError(ForbiddenError):
    """Permiso denegado para registrar o consultar entregas (HTTP 403)."""

    def __init__(self, message: str = "No posee permisos para esta operación.") -> None:
        """Inicializa con el mensaje (default: permiso denegado)."""
        super().__init__(message)
