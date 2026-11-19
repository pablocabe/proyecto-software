"""Respuestas de error JSON uniformes para ``web/api/``.

Contrato:
- JSON ilegible / ausente → ``invalid_json`` 400.
- JSON válido que no es un objeto ``{...}`` → ``bad_request`` 400.
- Query / filtros inválidos → ``bad_request`` 400.
- Objeto JSON que no cumple el DTO (Pydantic) → ``validation_error`` 422.
"""

from __future__ import annotations

from flask import jsonify, request
from pydantic import ValidationError


def api_error(code: str, message: str, status: int, fields: dict | None = None):
    """Sobre ``{"error": {"code", "message", "fields"?}}`` con status HTTP."""
    payload = {"error": {"code": code, "message": message}}
    if fields:
        payload["error"]["fields"] = fields
    return jsonify(payload), status


def read_json_object(
    *,
    invalid_json_message: str = "No se enviaron datos JSON válidos.",
    not_object_message: str = "Datos de entrada inválidos.",
) -> tuple[dict | None, tuple | None]:
    """Lee el body y exige un objeto JSON.

    Devuelve ``(body, None)`` si está bien, o ``(None, respuesta_error)`` si no.

    - Ausente / ilegible → 400 ``invalid_json``.
    - JSON que no es ``dict`` → 400 ``bad_request``.
    El 422 queda para cuando ya hay objeto y falla Pydantic.
    """
    body = request.get_json(silent=True)
    if body is None:
        return None, api_error("invalid_json", invalid_json_message, 400)
    if not isinstance(body, dict):
        return None, api_error("bad_request", not_object_message, 400)
    return body, None


def pydantic_error_fields(error: ValidationError) -> dict[str, list[str]]:
    """Serializa ``ValidationError`` sin context ni input (Enunciado §9)."""
    fields: dict[str, list[str]] = {}
    for item in error.errors(include_context=False, include_input=False):
        campo = str(item["loc"][0]) if item["loc"] else "body"
        fields.setdefault(campo, []).append(item.get("type") or item.get("msg", "Campo inválido"))
    return fields


def body_validation_error(
    error: ValidationError,
    message: str = "Datos de entrada inválidos.",
):
    """Objeto JSON que no cumple el DTO → 422 ``validation_error``."""
    return api_error("validation_error", message, 422, pydantic_error_fields(error))


def query_validation_error(
    error: ValidationError,
    message: str = "Parámetros de filtro o paginación inválidos.",
):
    """Query / filtros inválidos → 400 ``bad_request``."""
    return api_error("bad_request", message, 400, pydantic_error_fields(error))
