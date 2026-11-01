"""API JSON para la gestión de cupos.

GET  /api/quotas
GET  /api/quotas/<quota_id>
POST /api/quotas
PUT  /api/quotas/<quota_id>
DELETE /api/quotas/<quota_id>

Query de listado: sector_id, meal_type_id, page, per_page,
sort_by (id|sector_id|sector|meal_type_id|amount|created_at), sort_dir (asc|desc).
`sort_by=sector` es alias de `sector_id` (orden por sector).
"""

from flask import Blueprint, g, jsonify, request, url_for
from pydantic import ValidationError

from core.constants.roles import ROLE_JEFE_DE_SERVICIO
from core.exceptions.quota import (
    QuotaForbiddenError,
    QuotaNotFoundError,
    QuotaValidationError,
)
from core.services.quota_service import QuotaService
from core.services.system_setting_service import SystemSettingService

from core.validators.quota_validator import QuotaFormDTO

from web.helpers.jwt_auth import api_permission_required, role_name_of

quotas_api_bp = Blueprint(
    "api_quotas",
    __name__,
    url_prefix="/api/quotas",
)

_SORT_FIELDS = frozenset(
    {
        "id",
        "sector_id",
        "sector",  # alias de sector_id
        "meal_type_id",
        "amount",
        "created_at",
    }
)
_SORT_ALIASES = {"sector": "sector_id"}


def _quota_dict(quota) -> dict:
    """Convierte un cupo en un diccionario para responder JSON."""
    return {
        "id": quota.id,
        "sector_id": quota.sector_id,
        "meal_type_id": quota.meal_type_id,
        "amount": quota.amount,
    }


def _dto_validation_error(error: ValidationError):
    """Convierte los errores del DTO en una respuesta JSON."""
    fields = {}

    for item in error.errors(include_context=False, include_input=False):
        field = str(item["loc"][0])
        fields.setdefault(field, []).append(item["type"])

    return (
        jsonify(
            {
                "error": {
                    "code": "validation_error",
                    "message": "Los datos enviados no son válidos.",
                    "fields": fields,
                }
            }
        ),
        422,
    )


def _business_validation_error(error: QuotaValidationError):
    """Convierte los errores del servicio en una respuesta JSON."""
    fields = {field: [code] for field, code in error.errors.items()}

    status = 422

    if "quota_already_exists" in error.errors.values():
        status = 409

    return (
        jsonify(
            {
                "error": {
                    "code": "conflict" if status == 409 else "validation_error",
                    "message": "No se pudo guardar el cupo.",
                    "fields": fields,
                }
            }
        ),
        status,
    )


# --------------------------------------------------
# GET /api/quotas
# --------------------------------------------------


@quotas_api_bp.get("")
@quotas_api_bp.get("/")
@api_permission_required("quota_index")
def list_quotas():
    """Lista cupos con filtros, orden (p. ej. por sector) y paginación."""

    user = g.api_user
    role_name = role_name_of(user)

    chief_id = None
    if role_name == ROLE_JEFE_DE_SERVICIO:
        chief_id = user.id

    sector_id = request.args.get("sector_id", type=int)
    meal_type_id = request.args.get("meal_type_id", type=int)
    page = max(1, request.args.get("page", default=1, type=int))
    max_pp = SystemSettingService.get_items_per_page()
    req_pp = request.args.get("per_page", type=int)
    per_page = req_pp if (req_pp and 1 <= req_pp <= max_pp) else max_pp

    sort_by = (request.args.get("sort_by") or "id").strip().lower()
    sort_by = sort_by if sort_by in _SORT_FIELDS else "id"
    sort_by = _SORT_ALIASES.get(sort_by, sort_by)
    sort_dir = (
        "desc" if (request.args.get("sort_dir") or "asc").strip().lower() == "desc" else "asc"
    )

    try:
        quotas, total = QuotaService.list(
            sector_id=sector_id,
            meal_type_id=meal_type_id,
            chief_id=chief_id,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            per_page=per_page,
        )
    except QuotaForbiddenError:
        return (
            jsonify(
                {
                    "error": {
                        "code": "forbidden",
                        "message": "No tenés permisos para consultar los cupos de otro sector.",
                    }
                }
            ),
            403,
        )

    return (
        jsonify(
            {
                "data": [_quota_dict(quota) for quota in quotas],
                "meta": {
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "total_pages": (max(1, (total + per_page - 1) // per_page) if total else 1),
                },
            }
        ),
        200,
    )


# --------------------------------------------------
# GET /api/quotas/<quota_id>
# --------------------------------------------------


@quotas_api_bp.get("/<int:quota_id>")
@api_permission_required("quota_show")
def get_quota(quota_id: int):
    """Consulta un cupo por ID."""

    user = g.api_user
    role_name = role_name_of(user)

    chief_id = None
    if role_name == ROLE_JEFE_DE_SERVICIO:
        chief_id = user.id

    try:
        quota = QuotaService.get(
            quota_id,
            chief_id=chief_id,
        )

    except QuotaNotFoundError:
        return (
            jsonify(
                {
                    "error": {
                        "code": "not_found",
                        "message": "El cupo no existe.",
                    }
                }
            ),
            404,
        )

    except QuotaForbiddenError:
        return (
            jsonify(
                {
                    "error": {
                        "code": "forbidden",
                        "message": "No tenés permisos para consultar este cupo.",
                    }
                }
            ),
            403,
        )

    return jsonify(_quota_dict(quota)), 200


# --------------------------------------------------
# POST /api/quotas
# --------------------------------------------------


@quotas_api_bp.post("")
@quotas_api_bp.post("/")
@api_permission_required("quota_new")
def create_quota():
    """Crea un nuevo cupo."""

    payload = request.get_json(silent=True)

    if payload is None:
        return (
            jsonify(
                {
                    "error": {
                        "code": "invalid_json",
                        "message": "Se esperaba un cuerpo JSON.",
                    }
                }
            ),
            400,
        )
    if not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Los datos enviados no son válidos.",
                    }
                }
            ),
            422,
        )

    # Validación del DTO (capa 1)
    try:
        dto = QuotaFormDTO(**payload)
    except ValidationError as error:
        return _dto_validation_error(error)

    # Validación de negocio (capa 2)
    try:
        quota = QuotaService.create(dto)
    except QuotaValidationError as error:
        return _business_validation_error(error)

    return (
        jsonify({"data": _quota_dict(quota)}),
        201,
        {"Location": url_for("api_quotas.get_quota", quota_id=quota.id)},
    )


# --------------------------------------------------
# PUT /api/quotas/<quota_id>
# --------------------------------------------------


@quotas_api_bp.put("/<int:quota_id>")
@api_permission_required("quota_update")
def update_quota(quota_id: int):
    """Modifica un cupo existente."""

    payload = request.get_json(silent=True)

    if payload is None:
        return (
            jsonify(
                {
                    "error": {
                        "code": "invalid_json",
                        "message": "Se esperaba un cuerpo JSON.",
                    }
                }
            ),
            400,
        )
    if not isinstance(payload, dict):
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Los datos enviados no son válidos.",
                    }
                }
            ),
            422,
        )

    # Validación del DTO (capa 1)
    try:
        dto = QuotaFormDTO(**payload)
    except ValidationError as error:
        return _dto_validation_error(error)

    # Validación de negocio (capa 2)
    try:
        quota = QuotaService.update(quota_id, dto)

    except QuotaNotFoundError:
        return (
            jsonify(
                {
                    "error": {
                        "code": "not_found",
                        "message": "El cupo no existe.",
                    }
                }
            ),
            404,
        )

    except QuotaValidationError as error:
        return _business_validation_error(error)

    return jsonify({"data": _quota_dict(quota)}), 200


# --------------------------------------------------
# DELETE /api/quotas/<quota_id>
# --------------------------------------------------


@quotas_api_bp.delete("/<int:quota_id>")
@api_permission_required("quota_destroy")
def delete_quota(quota_id: int):
    """Elimina un cupo existente."""

    try:
        QuotaService.destroy(quota_id)

    except QuotaNotFoundError:
        return (
            jsonify(
                {
                    "error": {
                        "code": "not_found",
                        "message": "El cupo no existe.",
                    }
                }
            ),
            404,
        )

    return "", 204
