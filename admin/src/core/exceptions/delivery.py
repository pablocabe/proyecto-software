"""Excepciones del módulo de entregas (Sector Comedor)."""

from core.exceptions.base import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)


class DeliveryValidationError(ValidationError):
    """Errores de validación de negocio / datos inválidos (HTTP 400)."""

    status_code: int = 400

    def __init__(self, errors: dict[str, str] | str, status_code: int = 400) -> None:
        """Inicializa con mapa de errores y status HTTP."""
        super().__init__(errors)
        self.status_code = status_code


class DeliveryNotFoundError(NotFoundError):
    """Recurso no encontrado (HTTP 404)."""

    def __init__(self, message: str = "Entrega no encontrada.") -> None:
        """Inicializa con el mensaje (default: entrega no encontrada)."""
        super().__init__(message)


class DeliveryConflictError(ConflictError):
    """Conflicto: la comida ya fue entregada previamente (HTTP 409)."""

    def __init__(self, message: str) -> None:
        """Propaga el mensaje de conflicto."""
        super().__init__(message)


class DeliveryForbiddenError(ForbiddenError):
    """Permiso denegado para registrar o consultar entregas (HTTP 403)."""

    def __init__(self, message: str = "No posee permisos para esta operación.") -> None:
        """Inicializa con el mensaje (default: permiso denegado)."""
        super().__init__(message)
