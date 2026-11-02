"""Excepciones del módulo de autorizaciones (Servicio de Alimentación)."""

from core.exceptions.base import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)


class AuthorizationValidationError(ValidationError):
    """Errores de validación de negocio / datos inválidos (HTTP 400 / 422)."""

    status_code: int = 400

    def __init__(self, errors: dict[str, str] | str, status_code: int = 400) -> None:
        super().__init__(errors)
        self.status_code = status_code


class AuthorizationBadRequestError(AuthorizationValidationError):
    """Solicitud inválida para una operación de autorización (HTTP 400)."""

    def __init__(self, errors: dict[str, str] | str) -> None:
        super().__init__(errors, status_code=400)


class AuthorizationNotFoundError(NotFoundError):
    """El recurso solicitado no fue encontrado (HTTP 404)."""

    def __init__(self, message: str = "Recurso no encontrado.") -> None:
        super().__init__(message)


class AuthorizationConflictError(ConflictError):
    """Conflicto con el estado actual del pedido o de la autorización (HTTP 409)."""

    def __init__(self, message: str) -> None:
        super().__init__(message)


class AuthorizationForbiddenError(ForbiddenError):
    """El usuario no posee permisos suficientes para esta operación (HTTP 403)."""

    def __init__(self, message: str = "No posee permisos para esta operación.") -> None:
        super().__init__(message)
