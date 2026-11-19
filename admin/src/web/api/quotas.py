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

from core.validators.quota_validator import QuotaFormDTO

from web.helpers.api_errors import api_error, body_validation_error, read_json_object
from web.helpers.api_pagination import paginated_json, parse_int, parse_page_args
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


def _normalize_quota_payload(payload: dict, current_quota=None) -> dict:
    """Normaliza aliases (sector/meal_type) y completa IDs omitidos en PUT."""
    normalized = dict(payload)
    if "sector_id" not in normalized and "sector" in normalized:
        normalized["sector_id"] = normalized["sector"]
    elif current_quota is not None and "sector_id" not in normalized:
        normalized["sector_id"] = current_quota.sector_id

    if "meal_type_id" not in normalized and "meal_type" in normalized:
        normalized["meal_type_id"] = normalized["meal_type"]
    elif current_quota is not None and "meal_type_id" not in normalized:
        normalized["meal_type_id"] = current_quota.meal_type_id

    return normalized


def _business_validation_error(error: QuotaValidationError):
    """Convierte los errores del servicio en una respuesta JSON según el estándar REST
    del proyecto.
    """
    fields = {field: [code] for field, code in error.errors.items()}
    codes = set(error.errors.values())

    if "quota_already_exists" in codes:
        return api_error(
            "conflict",
            "Ya existe otro cupo para el mismo sector y tipo de comida.",
            409,
            fields=fields,
        )

    if "sector_inactive" in codes:
        message = "No se pudo guardar el cupo. El sector seleccionado se encuentra inactivo."
    elif "sector_not_found" in codes and "meal_type_not_found" in codes:
        message = "No se pudo guardar el cupo. El sector y el tipo de comida indicados no existen."
    elif "sector_not_found" in codes:
        message = "No se pudo guardar el cupo. El sector indicado no existe."
    elif "meal_type_not_found" in codes:
        message = "No se pudo guardar el cupo. El tipo de comida indicado no existe."
    else:
        message = "No se pudo guardar el cupo. Los datos enviados no son válidos."

    return api_error(
        "validation_error",
        message,
        422,
        fields=fields,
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

    try:
        sector_id = parse_int(request.args.get("sector_id"))
        meal_type_id = parse_int(request.args.get("meal_type_id"))
        page, per_page = parse_page_args()
    except ValueError:
        return api_error(
            "bad_request",
            "Parámetros de filtro o paginación inválidos.",
            400,
        )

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
        return api_error(
            "forbidden",
            "No tenés permisos para consultar los cupos de otro sector.",
            403,
        )

    return paginated_json([_quota_dict(quota) for quota in quotas], total, page, per_page)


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
        return api_error("not_found", "El cupo no existe.", 404)

    except QuotaForbiddenError:
        return api_error(
            "forbidden",
            "No tenés permisos para consultar este cupo.",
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

    payload, error = read_json_object(
        invalid_json_message="Se esperaba un cuerpo JSON.",
        not_object_message="Los datos enviados no son válidos.",
    )
    if error is not None:
        return error

    # Validación del DTO (capa 1) — 422 si cantidad <= 0 o datos inválidos
    try:
        dto = QuotaFormDTO(**_normalize_quota_payload(payload))
    except ValidationError as error:
        return body_validation_error(error)

    # Validación de negocio (capa 2) — 422 si sector inactivo, 409 si duplicado
    try:
        quota = QuotaService.create(dto)
    except QuotaValidationError as error:
        return _business_validation_error(error)

    # Mismo cuerpo que GET/PUT: el cupo plano (sin wrapper `data`).
    return (
        jsonify(_quota_dict(quota)),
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

    payload, error = read_json_object(
        invalid_json_message="Se esperaba un cuerpo JSON.",
        not_object_message="Los datos enviados no son válidos.",
    )
    if error is not None:
        return error

    # 1. Verificar si el cupo existe (404 si no existe)
    try:
        current_quota = QuotaService.get(quota_id)
    except QuotaNotFoundError:
        return api_error("not_found", "El cupo no existe.", 404)

    normalized_payload = _normalize_quota_payload(payload, current_quota=current_quota)

    # 2. Validación del DTO (capa 1) — 422 si cantidad <= 0
    try:
        dto = QuotaFormDTO(**normalized_payload)
    except ValidationError as error:
        return body_validation_error(error)

    # 3. Validación de negocio (capa 2) — 422 si sector inactivo, 409 si duplicado
    try:
        quota = QuotaService.update(quota_id, dto)
    except QuotaNotFoundError:
        return api_error("not_found", "El cupo no existe.", 404)
    except QuotaValidationError as error:
        return _business_validation_error(error)

    return jsonify(_quota_dict(quota)), 200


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
        return api_error("not_found", "El cupo no existe.", 404)

    return "", 204
