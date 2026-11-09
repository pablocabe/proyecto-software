"""Excepciones del módulo de personal (Personnel)."""

from core.exceptions.base import ForbiddenError, NotFoundError, ValidationError


class PersonnelValidationError(ValidationError):
    """Errores de negocio/capa 2. `errors` es campo -> código en inglés."""

    def __init__(self, errors: dict[str, str], *, ctx: dict | None = None) -> None:
        """Guarda ctx opcional y el mapa campo→código."""
        self.ctx = ctx or {}
        super().__init__(errors)


class PersonnelNotFoundError(NotFoundError):
    """La persona solicitada no existe."""

    def __init__(self, message: str = "La persona solicitada no existe.") -> None:
        """Inicializa con el mensaje (default: persona inexistente)."""
        super().__init__(message)


class PersonnelForbiddenError(ForbiddenError):
    """El actor autenticado no puede operar sobre este personal."""

    def __init__(self, message: str = "No posee permisos para operar sobre este personal.") -> None:
        """Inicializa con el mensaje (default: permiso denegado sobre personal)."""
        super().__init__(message)
