"""API JSON para resúmenes estadísticos.

Endpoints:
- GET /api/summaries/requests       — Resumen de pedidos solicitados
- GET /api/summaries/authorizations — Resumen pedidos vs. autorizados
- GET /api/summaries/deliveries     — Resumen autorizados vs. entregados
"""

from flask import Blueprint, g, jsonify, request

from core.constants.roles import (
    ROLE_JEFE_DE_SERVICIO,
    ROLE_SERVICIO_ALIMENTACION,
)
from core.services.summary_service import SummaryService
from core.utils.dates import parse_optional_date
from web.helpers.jwt_auth import api_roles_required, role_name_of

summaries_api_bp = Blueprint("api_summaries", __name__, url_prefix="/api/summaries")

_SUMMARY_REQUEST_ROLES = (
    ROLE_SERVICIO_ALIMENTACION,
    ROLE_JEFE_DE_SERVICIO,
)
_SUMMARY_AUTH_ROLES = (
    ROLE_SERVICIO_ALIMENTACION,
)
_SUMMARY_DELIVERY_ROLES = (
    ROLE_SERVICIO_ALIMENTACION,
)

_VALID_AGRUPAMIENTOS = frozenset({"dia", "semana", "mes", "sector", "comida", "menu"})


def _api_error(code: str, message: str, status: int):
    return jsonify({"error": {"code": code, "message": message}}), status


def _parse_int(value: str | None) -> int | None:
    if not value or not value.strip():
        return None
    return int(value.strip())


def _parse_agrupamiento():
    """Lee y valida `agrupamiento` o `group_by`. Devuelve (valor|None, respuesta_error|None)."""
    raw = request.args.get("agrupamiento") or request.args.get("group_by")
    if raw is None or not str(raw).strip():
        return None, None
    value = str(raw).strip().lower()
    mapping = {
        "day": "dia",
        "week": "semana",
        "month": "mes",
        "meal": "comida",
    }
    value = mapping.get(value, value)
    if value not in _VALID_AGRUPAMIENTOS:
        return None, _api_error(
            "bad_request",
            "Agrupamiento inválido. Usá dia, semana, mes, sector, comida o menu.",
            400,
        )
    return value, None


def _parse_common_filters():
    """Parsea fechas y tipos de comida/menú. Lanza ValueError si son inválidos."""
    start_date = parse_optional_date(request.args.get("start_date") or request.args.get("fecha_desde"))
    end_date = parse_optional_date(request.args.get("end_date") or request.args.get("fecha_hasta"))
    meal_type_id = _parse_int(request.args.get("meal_type_id") or request.args.get("meal_type"))
    menu_type_id = _parse_int(request.args.get("menu_type_id") or request.args.get("menu_type"))
    return start_date, end_date, meal_type_id, menu_type_id


@summaries_api_bp.route("/requests", methods=["GET"])
@api_roles_required(*_SUMMARY_REQUEST_ROLES)
def get_requests_summary():
    """GET /api/summaries/requests — resumen de viandas solicitadas."""
    user = g.api_user
    role_name = role_name_of(user)

    # Regla: Si es Jefe de Servicio, se fuerza su propio sector
    if role_name == ROLE_JEFE_DE_SERVICIO:
        sector_id = user.sector_id
    else:
        sector_id = _parse_int(request.args.get("sector_id") or request.args.get("sector"))

    agrupamiento, error = _parse_agrupamiento()
    if error is not None:
        return error

    try:
        start_date, end_date, meal_type_id, menu_type_id = _parse_common_filters()
    except ValueError:
        return _api_error("bad_request", "Parámetros de filtro o fechas inválidos (use YYYY-MM-DD).", 400)

    summary = SummaryService.get_requests_summary(
        sector_id=sector_id,
        start_date=start_date,
        end_date=end_date,
        meal_type_id=meal_type_id,
        menu_type_id=menu_type_id,
        agrupamiento=agrupamiento,
    )

    return jsonify(summary), 200


@summaries_api_bp.route("/authorizations", methods=["GET"])
@api_roles_required(*_SUMMARY_AUTH_ROLES)
def get_authorizations_summary():
    """GET /api/summaries/authorizations — resumen solicitados vs. autorizados."""
    sector_id = _parse_int(request.args.get("sector_id") or request.args.get("sector"))

    agrupamiento, error = _parse_agrupamiento()
    if error is not None:
        return error

    try:
        start_date, end_date, meal_type_id, menu_type_id = _parse_common_filters()
    except ValueError:
        return _api_error("bad_request", "Parámetros de filtro o fechas inválidos (use YYYY-MM-DD).", 400)

    summary = SummaryService.get_authorizations_summary(
        sector_id=sector_id,
        start_date=start_date,
        end_date=end_date,
        meal_type_id=meal_type_id,
        menu_type_id=menu_type_id,
        agrupamiento=agrupamiento,
    )

    return jsonify(summary), 200


@summaries_api_bp.route("/deliveries", methods=["GET"])
@api_roles_required(*_SUMMARY_DELIVERY_ROLES)
def get_deliveries_summary():
    """GET /api/summaries/deliveries — resumen autorizados vs. entregados."""
    sector_id = _parse_int(request.args.get("sector_id") or request.args.get("sector"))

    agrupamiento, error = _parse_agrupamiento()
    if error is not None:
        return error

    try:
        start_date, end_date, meal_type_id, menu_type_id = _parse_common_filters()
    except ValueError:
        return _api_error("bad_request", "Parámetros de filtro o fechas inválidos (use YYYY-MM-DD).", 400)

    summary = SummaryService.get_deliveries_summary(
        sector_id=sector_id,
        start_date=start_date,
        end_date=end_date,
        meal_type_id=meal_type_id,
        menu_type_id=menu_type_id,
        agrupamiento=agrupamiento,
    )

    return jsonify(summary), 200
