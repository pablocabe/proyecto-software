"""Manejadores de errores centralizados (Separación de Responsabilidades).

Responsabilidades:
- Capturar excepciones de dominio (core.exceptions) y mapearlas a códigos HTTP (422, 403, 404, 409).
- Capturar errores de validación de esquemas (Pydantic ValidationError) y formatear campos.
  Un JSON que se pudo leer y no cumple el contrato responde 422. El cuerpo
  ilegible lo responden los controladores con 400, antes de llegar acá.
- Discriminar el canal de la solicitud:
    * Si es una petición API (/api/*) o el cliente pide JSON (``wants_json``), responde con JSON estándar (Enunciado §9).
    * Si es una petición Web tradicional, renderiza la plantilla HTML de error correspondiente.
- Registrar la traza de las excepciones que nadie atrapó, y los nombres de
  campo cuando una validación llega hasta acá. El status HTTP de los
  rechazos lo anota el ``after_request`` de ``create_app`` (ver docs/LOGS.md).
"""

import logging
from dataclasses import dataclass

from flask import Flask, current_app, jsonify, render_template, request
from pydantic import ValidationError as PydanticValidationError
from werkzeug.exceptions import HTTPException

from core.exceptions.base import (
    AppException,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError as DomainValidationError,
)

from ..helpers.form_errors import codigos_en_espanol, mensajes_en_espanol
from ..helpers.http import wants_json

logger = logging.getLogger(__name__)


@dataclass
class ErrorHandler:
    """Datos de un error HTTP: código, mensaje y descripción."""
    code: int
    message: str
    description: str


def _is_api_path() -> bool:
    """True solo en ``/api/*``. El modal de la app privada no usa este sobre."""
    return request.path.startswith("/api/")


def _is_api_request() -> bool:
    """True si el error debe salir en JSON y no en ``error.html``.

    Cubre ``/api/*`` y también un modal de la app privada que pidió JSON.
    El sobre no es el mismo: la API usa ``error.code``; el modal usa
    ``success`` / ``errors``, que es lo que lee el formulario.
    """
    return _is_api_path() or wants_json()


def _modal_validation(errors: dict[str, str]):
    """422 del formulario. Mismo cuerpo que arman los controladores."""
    return jsonify({"success": False, "errors": errors}), 422


def _api_error(code: str, message: str, status: int, fields: dict | None = None):
    """Genera la respuesta de error estándar en formato JSON (Enunciado §9)."""
    payload = {"error": {"code": code, "message": message}}
    if fields:
        payload["error"]["fields"] = fields
    return jsonify(payload), status


# ---------------------------------------------------------------------------
# Handlers para Excepciones de Dominio (core.exceptions)
# ---------------------------------------------------------------------------


def _log_validation(fields: dict | None) -> None:
    """Anota la validación que llegó al manejador, sin valores de los campos.

    El ``after_request`` ya registra status, método, ruta y usuario. Acá
    solo suman los nombres de campo. Los valores pueden ser una contraseña.
    """
    nombres = ",".join(fields) if fields else "-"
    logger.warning(
        "Validación rechazada %s %s campos=%s",
        request.method,
        request.path,
        nombres,
    )


def handle_domain_validation_error(e: DomainValidationError):
    """Reglas de negocio sobre datos ya leídos (HTTP 422)."""
    fields = e.errors if isinstance(getattr(e, "errors", None), dict) else None
    msg = (
        str(e.errors) if isinstance(getattr(e, "errors", None), (str, dict)) else str(e)
    )
    _log_validation(fields)
    if _is_api_path():
        return _api_error("validation_error", msg, 422, fields=fields)
    if wants_json():
        if isinstance(fields, dict):
            errores = codigos_en_espanol({str(k): str(v) for k, v in fields.items()})
        else:
            errores = {"form": msg}
        return _modal_validation(errores)
    error = ErrorHandler(code=422, message="Error de validación", description=msg)
    return render_template("error.html", error=error), 422


def handle_pydantic_validation_error(e: PydanticValidationError):
    """JSON o formulario que se pudo leer y no cumple el contrato (HTTP 422)."""
    fields: dict[str, list[str]] = {}
    for item in e.errors(include_context=False, include_input=False):
        campo = str(item["loc"][0]) if item["loc"] else "body"
        fields.setdefault(campo, []).append(item.get("type") or item.get("msg", "Campo inválido"))
    _log_validation(fields)
    if _is_api_path():
        return _api_error(
            "validation_error", "Datos de entrada inválidos.", 422, fields=fields
        )
    if wants_json():
        return _modal_validation(mensajes_en_espanol(e))
    error = ErrorHandler(
        code=422,
        message="Datos inválidos",
        description="Los datos enviados no son válidos.",
    )
    return render_template("error.html", error=error), 422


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
            422: "validation_error",
            500: "internal_server_error",
        }
        return _api_error(code_map.get(code, "http_error"), description, code)
    error = ErrorHandler(code=code, message=e.name, description=description)
    return render_template("error.html", error=error), code


# ---------------------------------------------------------------------------
# Funciones individuales de compatibilidad con código existente
# ---------------------------------------------------------------------------


def bad_request(e):
    """Maneja el error 400 (solicitud incorrecta)."""
    return (
        handle_http_exception(e)
        if isinstance(e, HTTPException)
        else handle_http_exception(
            HTTPException(description="Solicitud incorrecta.", response=None)
        )
    )


def unauthorized(e):
    """Maneja el error 401 (sin sesión)."""
    return (
        handle_http_exception(e)
        if isinstance(e, HTTPException)
        else handle_http_exception(
            HTTPException(
                description="Debes iniciar sesión para acceder.", response=None
            )
        )
    )


def forbidden(e):
    """Maneja el error 403 (acceso denegado)."""
    return (
        handle_http_exception(e)
        if isinstance(e, HTTPException)
        else handle_http_exception(
            HTTPException(description="Acceso denegado.", response=None)
        )
    )


def not_found(e):
    """Maneja el error 404 (recurso inexistente)."""
    return (
        handle_http_exception(e)
        if isinstance(e, HTTPException)
        else handle_http_exception(
            HTTPException(description="El recurso solicitado no existe.", response=None)
        )
    )


def internal_server_error(e):
    """Maneja el error 500 (error interno)."""
    return (
        handle_http_exception(e)
        if isinstance(e, HTTPException)
        else handle_http_exception(
            HTTPException(description="Error interno del servidor.", response=None)
        )
    )


def handle_unexpected_exception(e: Exception):
    """Registra la traza de una excepción que ningún controlador atrapó.

    La respuesta al cliente no incluye el mensaje interno. En debug y en
    testing se relanza después de loguear, para que el debugger y pytest
    sigan viendo el error original. Flask, con debug activo, no la escribe
    por su cuenta: por eso el registro está acá.
    """
    logger.exception("Excepción no controlada en %s %s", request.method, request.path)
    if current_app.debug or current_app.testing:
        raise e
    if _is_api_request():
        return _api_error("internal_error", "Error interno del servidor.", 500)
    error = ErrorHandler(
        code=500,
        message="Error interno del servidor",
        description="Ocurrió un error inesperado.",
    )
    return render_template("error.html", error=error), 500


# ---------------------------------------------------------------------------
# Registro unificado en la Application Factory
# ---------------------------------------------------------------------------


def register_error_handlers(app: Flask) -> None:
    """Registra todos los manejadores de errores en la instancia de Flask."""
    # 1. Excepciones de Dominio (core.exceptions)
    app.register_error_handler(DomainValidationError, handle_domain_validation_error)
    app.register_error_handler(
        PydanticValidationError, handle_pydantic_validation_error
    )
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

    # 3. Cualquier otra excepción. Los tipos de arriba ganan por ser más específicos.
    app.register_error_handler(Exception, handle_unexpected_exception)
