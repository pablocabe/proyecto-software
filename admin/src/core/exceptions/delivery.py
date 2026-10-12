"""Excepciones del módulo de entregas (Sector Comedor)."""

from core.exceptions.base import ConflictError, ForbiddenError, NotFoundError, ValidationError


class DeliveryValidationError(ValidationError):
    """Errores de validación de negocio / datos inválidos (HTTP 400)."""

    def __init__(self, message: str) -> None:
        super().__init__(message)


class DeliveryNotFoundError(NotFoundError):
    """Recurso no encontrado (HTTP 404)."""

    def __init__(self, message: str = "Entrega no encontrada.") -> None:
        super().__init__(message)


class DeliveryConflictError(ConflictError):
    """Conflicto: la comida ya fue entregada previamente (HTTP 409)."""

    def __init__(self, message: str) -> None:
        super().__init__(message)


class DeliveryForbiddenError(ForbiddenError):
    """Permiso denegado para registrar o consultar entregas (HTTP 403)."""

    def __init__(self, message: str = "No posee permisos para esta operación.") -> None:
        super().__init__(message)

