"""Excepciones del módulo de sectores (Sectors)."""

from core.exceptions.base import NotFoundError, ValidationError


class SectorValidationError(ValidationError):
    """Errores de negocio/capa 2. `errors` es campo -> código en inglés."""

    def __init__(self, errors: dict[str, str]) -> None:
        """Propaga el mapa de errores de negocio del sector."""
        super().__init__(errors)


class SectorNotFoundError(NotFoundError):
    """El sector solicitado no existe."""

    def __init__(self, message: str = "El sector solicitado no existe.") -> None:
        """Inicializa con el mensaje (default: sector inexistente)."""
        super().__init__(message)
