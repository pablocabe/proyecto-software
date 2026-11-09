"""Excepciones del módulo de pedidos (Orders)."""

from datetime import date
from typing import Any

from core.exceptions.base import (
    AppException,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)


class OrderValidationError(ValidationError):
    """Errores de negocio/capa 2 para Order. `errors` mapea campo -> código de error en inglés o
    dict/str."""

    def __init__(self, errors: dict[str, Any] | str, status_code: int = 422) -> None:
        """Guarda status_code (422 por defecto) y el mapa de errores."""
        self.status_code = status_code
        super().__init__(errors)


class OrderBadRequestError(OrderValidationError):
    """Datos o referencias inválidas de negocio que responden HTTP 400 (ej. persona inactiva o de
    otro sector)."""

    def __init__(self, errors: dict[str, Any] | str) -> None:
        """Delega en OrderValidationError con status_code=400."""
        super().__init__(errors, status_code=400)


class OrderNotFoundError(NotFoundError):
    """El pedido solicitado no fue encontrado (HTTP 404)."""

    def __init__(self, message: str = "Pedido no encontrado.") -> None:
        """Inicializa con el mensaje (default: pedido no encontrado)."""
        super().__init__(message)


class OrderConflictError(ConflictError):
    """Conflicto con el estado actual del pedido o duplicado (HTTP 409)."""

    def __init__(
        self,
        message: str = "Conflicto con el pedido.",
        fields: dict[str, Any] | None = None,
    ) -> None:
        """Guarda fields opcionales y el mensaje de conflicto."""
        self.fields = fields
        super().__init__(message)


class OrderForbiddenError(ForbiddenError):
    """El usuario no posee permisos para esta operación sobre el pedido (HTTP 403)."""

    def __init__(self, message: str = "No posee permisos para operar sobre este pedido.") -> None:
        """Inicializa con el mensaje (default: permiso denegado sobre el pedido)."""
        super().__init__(message)


class OrderCutoffError(AppException):
    """Alguna fecha ya superó el horario de corte (HTTP 400). No se guarda ningún día."""

    def __init__(
        self,
        dates: list[date],
        message: str = "Hay fechas cuyo horario de corte ya pasó.",
    ) -> None:
        """Guarda las fechas que ya pasaron el corte."""
        self.dates = dates
        super().__init__(message)
