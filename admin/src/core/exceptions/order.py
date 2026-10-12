"""Excepciones del módulo de pedidos (Orders)."""

from core.exceptions.base import ValidationError


class OrderValidationError(ValidationError):
    """Errores de negocio/capa 2 para Order. `errors` mapea campo -> código de error en inglés."""

    def __init__(self, errors: dict[str, str]) -> None:
        super().__init__(errors)

