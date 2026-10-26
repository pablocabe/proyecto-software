"""Excepciones del módulo de pedidos (Orders)."""

from datetime import date

from core.exceptions.base import AppException, ConflictError, ForbiddenError, NotFoundError, ValidationError


class OrderValidationError(ValidationError):
    """Errores de negocio/capa 2 para Order. `errors` mapea campo -> código de error en inglés o dict/str."""

    def __init__(self, errors: dict[str, str] | str) -> None:
        super().__init__(errors)


class OrderNotFoundError(NotFoundError):
    """El pedido solicitado no fue encontrado (HTTP 404)."""

    def __init__(self, message: str = "Pedido no encontrado.") -> None:
        super().__init__(message)


class OrderConflictError(ConflictError):
    """Conflicto con el estado actual del pedido o duplicado (HTTP 409)."""

    def __init__(self, message: str = "Conflicto con el pedido.") -> None:
        super().__init__(message)


class OrderForbiddenError(ForbiddenError):
    """El usuario no posee permisos para esta operación sobre el pedido (HTTP 403)."""

    def __init__(self, message: str = "No posee permisos para operar sobre este pedido.") -> None:
        super().__init__(message)


class OrderCutoffError(AppException):
    """Alguna fecha ya superó el horario de corte (HTTP 400). No se guarda ningún día."""

    def __init__(
        self,
        dates: list[date],
        message: str = "Hay fechas cuyo horario de corte ya pasó.",
    ) -> None:
        self.dates = dates
        super().__init__(message)


