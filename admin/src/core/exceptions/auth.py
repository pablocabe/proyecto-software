"""Excepciones de autenticación y sesión."""

from core.exceptions.base import AppException


class AuthError(AppException):
    """Fallo de autenticación. `code` en inglés para traducir en la capa web."""

    def __init__(self, code: str) -> None:
        """Guarda el código de error de autenticación."""
        self.code = code
        super().__init__(code)
