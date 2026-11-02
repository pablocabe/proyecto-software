"""Clases base para excepciones del dominio / capa core."""


class AppException(Exception):
    """Excepción base del sistema."""

    def __init__(self, message: str = "Ocurrió un error inesperado.") -> None:
        self.message = message
        super().__init__(message)


class ValidationError(AppException):
    """Regla de negocio sobre datos ya leídos (HTTP 422 en la API)."""

    def __init__(self, errors: dict[str, str] | str) -> None:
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
        super().__init__(message)


class ConflictError(AppException):
    """Excepción base para conflictos de estado o duplicados (HTTP 409)."""

    def __init__(self, message: str = "Conflicto en la operación solicitada.") -> None:
        super().__init__(message)


class ForbiddenError(AppException):
    """Excepción base para operaciones no autorizadas por reglas de negocio (HTTP 403)."""

    def __init__(self, message: str = "No posee permisos para realizar esta operación.") -> None:
        super().__init__(message)
