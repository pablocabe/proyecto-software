"""Clases base para excepciones del dominio / capa core."""


class AppException(Exception):
    """Excepción base del sistema."""

    def __init__(self, message: str = "Ocurrió un error inesperado.") -> None:
        """Guarda el mensaje y lo pasa a Exception."""
        self.message = message
        super().__init__(message)


class ValidationError(AppException):
    """Regla de negocio sobre datos ya leídos (HTTP 422 en la API)."""

    def __init__(self, errors: dict[str, str] | str) -> None:
        """Normaliza dict o str de errores a un mensaje legible."""
        self.errors = errors
        message = (
            str(errors)
            if isinstance(errors, str)
            else ", ".join(f"{k}: {v}" for k, v in errors.items())
        )
        super().__init__(message)


class NotFoundError(AppException):
    """Excepción base para entidades o recursos no encontrados (HTTP 404)."""

    def __init__(self, message: str = "Recurso no encontrado.") -> None:
        """Inicializa con el mensaje (default: recurso no encontrado)."""
        super().__init__(message)


class ConflictError(AppException):
    """Excepción base para conflictos de estado o duplicados (HTTP 409)."""

    def __init__(self, message: str = "Conflicto en la operación solicitada.") -> None:
        """Inicializa con el mensaje (default: conflicto)."""
        super().__init__(message)


class ForbiddenError(AppException):
    """Excepción base para operaciones no autorizadas por reglas de negocio (HTTP 403)."""

    def __init__(self, message: str = "No posee permisos para realizar esta operación.") -> None:
        """Inicializa con el mensaje (default: operación prohibida)."""
        super().__init__(message)
