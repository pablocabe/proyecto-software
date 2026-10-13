"""Manejadores de errores centralizados (Separación de Responsabilidades).

Responsabilidades:
- Capturar excepciones de dominio (core.exceptions) y mapearlas a códigos HTTP (400, 403, 404, 409).
- Capturar errores de validación de esquemas (Pydantic ValidationError) y formatear campos.
- Discriminar el canal de la solicitud:
    * Si es una petición API (/api/*) o el cliente pide JSON (``wants_json``), responde con JSON estándar (Enunciado §9).
    * Si es una petición Web tradicional, renderiza la plantilla HTML de error correspondiente.
"""

from dataclasses import dataclass

from flask import Flask, jsonify, render_template, request
from pydantic import ValidationError as PydanticValidationError
from werkzeug.exceptions import HTTPException

from core.exceptions.base import (
    AppException,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError as DomainValidationError,
)

from ..helpers.http import wants_json


@dataclass
class ErrorHandler:
    code: int
    message: str
    description: str


def _is_api_request() -> bool:
    """True si el error debe salir en el sobre JSON de la API (Enunciado §9).

    Cubre ``/api/*`` y también un modal de la app privada que pidió JSON.
    El cuerpo de los formularios (``success`` / ``errors``) lo arman los
    controladores; este manejador solo entra cuando nadie respondió antes
    (404, 500, excepciones de dominio).
    """
    return request.path.startswith("/api/") or wants_json()


def _api_error(code: str, message: str, status: int, fields: dict | None = None):
    """Genera la respuesta de error estándar en formato JSON (Enunciado §9)."""
    payload = {"error": {"code": code, "message": message}}
    if fields:
        payload["error"]["fields"] = fields
    return jsonify(payload), status


# ---------------------------------------------------------------------------
# Handlers para Excepciones de Dominio (core.exceptions)
# ---------------------------------------------------------------------------

def handle_domain_validation_error(e: DomainValidationError):
    """Maneja errores de validación de reglas de negocio (HTTP 400)."""
    fields = e.errors if isinstance(getattr(e, "errors", None), dict) else None
    msg = str(e.errors) if isinstance(getattr(e, "errors", None), (str, dict)) else str(e)
    if _is_api_request():
        return _api_error("validation_error", msg, 400, fields=fields)
    error = ErrorHandler(code=400, message="Error de validación", description=msg)
    return render_template("error.html", error=error), 400


def handle_pydantic_validation_error(e: PydanticValidationError):
    """Maneja errores de validación de esquemas Pydantic (HTTP 400)."""
    fields: dict[str, list[str]] = {}
    for item in e.errors():
        campo = str(item["loc"][0]) if item["loc"] else "body"
        fields.setdefault(campo, []).append(item.get("msg", "Campo inválido"))
    if _is_api_request():
        return _api_error("validation_error", "Datos de entrada inválidos.", 400, fields=fields)
    error = ErrorHandler(code=400, message="Datos inválidos", description="Los datos enviados no son válidos.")
    return render_template("error.html", error=error), 400


def handle_not_found_error(e: NotFoundError):
    """Maneja entidades o recursos no encontrados (HTTP 404)."""
    msg = e.message if hasattr(e, "message") else str(e)
    if _is_api_request():
        return _api_error("not_found", msg, 404)
    error = ErrorHandler(code=404, message="Recurso no encontrado", description=msg)
    return render_template("error.html", error=error), 404


def handle_conflict_error(e: ConflictError):
    """Maneja conflictos de estado o registros duplicados (HTTP 409)."""
    msg = e.message if hasattr(e, "message") else str(e)
    if _is_api_request():
        return _api_error("conflict", msg, 409)
    error = ErrorHandler(code=409, message="Conflicto en la operación", description=msg)
    return render_template("error.html", error=error), 409


def handle_forbidden_error(e: ForbiddenError):
    """Maneja operaciones no permitidas por permisos o reglas (HTTP 403)."""
    msg = e.message if hasattr(e, "message") else str(e)
    if _is_api_request():
        return _api_error("forbidden", msg, 403)
    error = ErrorHandler(code=403, message="Acceso denegado", description=msg)
    return render_template("error.html", error=error), 403


def handle_generic_app_exception(e: AppException):
    """Maneja cualquier otra excepción derivada de AppException (HTTP 400)."""
    msg = e.message if hasattr(e, "message") else str(e)
    if _is_api_request():
        return _api_error("app_error", msg, 400)
    error = ErrorHandler(code=400, message="Error en la operación", description=msg)
    return render_template("error.html", error=error), 400


# ---------------------------------------------------------------------------
# Handlers para Códigos y Excepciones HTTP (Werkzeug)
# ---------------------------------------------------------------------------

def handle_http_exception(e: HTTPException):
    """Maneja excepciones HTTP estándar (400, 401, 403, 404, 405, 500)."""
    code = e.code or 500
    description = e.description or "Error en la solicitud."
    if _is_api_request():
        code_map = {
            400: "bad_request",
            401: "unauthorized",
            403: "forbidden",
            404: "not_found",
            405: "method_not_allowed",
            409: "conflict",
            500: "internal_server_error",
        }
        return _api_error(code_map.get(code, "http_error"), description, code)
    error = ErrorHandler(code=code, message=e.name, description=description)
    return render_template("error.html", error=error), code


# ---------------------------------------------------------------------------
# Funciones individuales de compatibilidad con código existente
# ---------------------------------------------------------------------------

def bad_request(e):
    return handle_http_exception(e) if isinstance(e, HTTPException) else handle_http_exception(HTTPException(description="Solicitud incorrecta.", response=None))


def unauthorized(e):
    return handle_http_exception(e) if isinstance(e, HTTPException) else handle_http_exception(HTTPException(description="Debes iniciar sesión para acceder.", response=None))


def forbidden(e):
    return handle_http_exception(e) if isinstance(e, HTTPException) else handle_http_exception(HTTPException(description="Acceso denegado.", response=None))


def not_found(e):
    return handle_http_exception(e) if isinstance(e, HTTPException) else handle_http_exception(HTTPException(description="El recurso solicitado no existe.", response=None))


def internal_server_error(e):
    return handle_http_exception(e) if isinstance(e, HTTPException) else handle_http_exception(HTTPException(description="Error interno del servidor.", response=None))


# ---------------------------------------------------------------------------
# Registro unificado en la Application Factory
# ---------------------------------------------------------------------------

def register_error_handlers(app: Flask) -> None:
    """Registra todos los manejadores de errores en la instancia de Flask."""
    # 1. Excepciones de Dominio (core.exceptions)
    app.register_error_handler(DomainValidationError, handle_domain_validation_error)
    app.register_error_handler(PydanticValidationError, handle_pydantic_validation_error)
    app.register_error_handler(NotFoundError, handle_not_found_error)
    app.register_error_handler(ConflictError, handle_conflict_error)
    app.register_error_handler(ForbiddenError, handle_forbidden_error)
    app.register_error_handler(AppException, handle_generic_app_exception)

    # 2. Excepciones HTTP de Werkzeug y códigos estándar
    app.register_error_handler(HTTPException, handle_http_exception)
    app.register_error_handler(400, handle_http_exception)
    app.register_error_handler(401, handle_http_exception)
    app.register_error_handler(403, handle_http_exception)
    app.register_error_handler(404, handle_http_exception)
    app.register_error_handler(405, handle_http_exception)
    app.register_error_handler(500, handle_http_exception)