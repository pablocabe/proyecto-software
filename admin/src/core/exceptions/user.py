"""Excepciones del módulo de usuarios (Users)."""

from core.exceptions.base import NotFoundError, ValidationError


class UserValidationError(ValidationError):
    """Errores de negocio/capa 2. `errors` es campo -> código en inglés."""

    def __init__(self, errors: dict[str, str]) -> None:
        """Propaga el mapa de errores de negocio del usuario."""
        super().__init__(errors)


class UserNotFoundError(NotFoundError):
    """El usuario pedido no existe."""

    def __init__(self, message: str = "El usuario pedido no existe.") -> None:
        """Inicializa con el mensaje (default: usuario inexistente)."""
        super().__init__(message)
