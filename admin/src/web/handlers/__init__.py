"""Manejadores de errores de la capa web."""

from web.handlers.error import (
    ErrorHandler,
    bad_request,
    forbidden,
    internal_server_error,
    not_found,
    register_error_handlers,
    unauthorized,
)

__all__ = [
    "ErrorHandler",
    "register_error_handlers",
    "bad_request",
    "unauthorized",
    "forbidden",
    "not_found",
    "internal_server_error",
]

