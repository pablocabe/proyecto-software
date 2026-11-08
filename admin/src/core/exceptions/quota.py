"""Excepciones del módulo de cupos (Quotas)."""

from core.exceptions.base import ForbiddenError, NotFoundError, ValidationError


class QuotaValidationError(ValidationError):
    """Errores de negocio: campo -> código en inglés."""

    def __init__(self, errors: dict[str, str]) -> None:
        """Propaga el mapa de errores de negocio del cupo."""
        super().__init__(errors)


class QuotaNotFoundError(NotFoundError):
    """El cupo solicitado no existe."""

    def __init__(self, message: str = "El cupo solicitado no existe.") -> None:
        """Inicializa con el mensaje (default: cupo inexistente)."""
        super().__init__(message)


class QuotaForbiddenError(ForbiddenError):
    """El usuario no tiene permiso para consultar o modificar estos cupos."""

    def __init__(self, message: str = "No posee permisos para operar sobre estos cupos.") -> None:
        """Inicializa con el mensaje (default: permiso denegado sobre cupos)."""
        super().__init__(message)
