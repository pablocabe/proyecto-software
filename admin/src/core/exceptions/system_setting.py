"""Excepciones de configuración del sistema."""

from core.exceptions.base import NotFoundError


class SettingNotFoundError(NotFoundError):
    """No existe la fila de configuración (id=1)."""

    def __init__(self, message: str = "No existe la configuración del sistema.") -> None:
        """Inicializa con el mensaje (default: configuración inexistente)."""
        super().__init__(message)
