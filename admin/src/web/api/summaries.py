"""Resúmenes de pedidos, autorizaciones y entregas.

Los tres aceptan condicion, agrupamiento (incluida condicion) y formato=csv.
El CSV pide el rango de fechas y solo lo emite Alimentación.
"""

from flask import Blueprint, Response, g, jsonify, request

from core.constants.roles import ROLE_JEFE_DE_SERVICIO, ROLE_SERVICIO_ALIMENTACION
from core.services.summary_service import SummaryService
from core.utils.csv import generate_csv_bytes
from core.utils.dates import (
    MAX_QUERY_RANGE_DAYS,
    date_range_exceeds_max,
    parse_optional_date,
)
from web.helpers.api_errors import api_error
from web.helpers.api_pagination import parse_int
from web.helpers.jwt_auth import api_permission_required, role_name_of

summaries_api_bp = Blueprint("api_summaries", __name__, url_prefix="/api/summaries")

_VALID_AGRUPAMIENTOS = frozenset({"dia", "semana", "mes", "sector", "comida", "menu", "condicion"})
_EVOLUTION_AGRUPAMIENTOS = frozenset({"dia", "semana", "mes"})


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
        "condition": "condicion",
    }
    value = mapping.get(value, value)
    if value not in _VALID_AGRUPAMIENTOS:
        return None, api_error(
            "bad_request",
            "Agrupamiento inválido. Usá dia, semana, mes, sector, comida, menu o condicion.",
            400,
        )
    return value, None


def _parse_condicion():
    """Lee `condicion` o `condition`. Vacío y «todas» no filtran."""
    raw = request.args.get("condicion")
    if raw is None:
        raw = request.args.get("condition")
    if raw is None or not str(raw).strip():
        return None, None
    value = str(raw).strip().lower().replace("ó", "o")
    if value == "todas":
        return None, None
    if value == "regular":
        return "Regular", None
    if value == "excepcion":
        return "Excepcion", None
    return None, api_error(
        "bad_request",
        "Condición inválida. Usá regular, excepcion o todas.",
        400,
    )


def _parse_formato():
    """Vacío deja el JSON. Cualquier cosa distinta de csv es 400."""
    raw = request.args.get("formato")
    if raw is None or not str(raw).strip():
        return None, None
    value = str(raw).strip().lower()
    if value != "csv":
        return None, api_error("bad_request", "Formato inválido. Usá csv.", 400)
    return "csv", None


def _parse_common_filters():
    """Parsea fechas y tipos de comida/menú. Lanza ValueError si son inválidos."""
    start_date = parse_optional_date(
        request.args.get("start_date") or request.args.get("fecha_desde")
    )
    end_date = parse_optional_date(request.args.get("end_date") or request.args.get("fecha_hasta"))
    meal_type_id = parse_int(request.args.get("meal_type_id") or request.args.get("meal_type"))
    menu_type_id = parse_int(request.args.get("menu_type_id") or request.args.get("menu_type"))
    return start_date, end_date, meal_type_id, menu_type_id


def _date_range_error(start_date, end_date):
    """Valida orden y tope de días cuando ambas fechas vienen informadas."""
    if start_date is None or end_date is None:
        return None
    if end_date < start_date:
        return api_error("bad_request", "El rango de fechas es inválido.", 400)
    if date_range_exceeds_max(start_date, end_date):
        return api_error(
            "bad_request",
            f"El rango de fechas no puede superar los {MAX_QUERY_RANGE_DAYS} días.",
            400,
        )
    return None


def _csv_access_error(start_date, end_date):
    """El CSV no se pagina y el rango es obligatorio. Solo lo pide Alimentación."""
    if role_name_of(g.api_user) != ROLE_SERVICIO_ALIMENTACION:
        return api_error(
            "forbidden",
            "Solo el Servicio de Alimentación puede exportar el resumen.",
            403,
        )
    if start_date is None or end_date is None:
        return api_error("bad_request", "El rango de fechas es obligatorio.", 400)
    return _date_range_error(start_date, end_date)


def _respond(summary: dict, filename: str, formato: str | None):
    """Devuelve el resumen en JSON o lo descarga como CSV."""
    if formato != "csv":
        return jsonify(summary), 200
    fieldnames, rows = SummaryService.csv_table(summary)
    payload = generate_csv_bytes(fieldnames, rows)
    return Response(
        payload,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


def _summary_query():
    """Filtros comunes de los tres resúmenes. El tercer valor es el error HTTP."""
    agrupamiento, error = _parse_agrupamiento()
    if error is not None:
        return None, None, error
    condition, error = _parse_condicion()
    if error is not None:
        return None, None, error
    formato, error = _parse_formato()
    if error is not None:
        return None, None, error
    status = request.args.get("status") or request.args.get("estado")
    if status is not None and not str(status).strip():
        status = None
    try:
        start_date, end_date, meal_type_id, menu_type_id = _parse_common_filters()
    except ValueError:
        return (
            None,
            None,
            api_error(
                "bad_request",
                "Parámetros de filtro o fechas inválidos (use YYYY-MM-DD).",
                400,
            ),
        )
    if formato == "csv":
        error = _csv_access_error(start_date, end_date)
        if error is not None:
            return None, None, error
    else:
        error = _date_range_error(start_date, end_date)
        if error is not None:
            return None, None, error
    return (
        {
            "start_date": start_date,
            "end_date": end_date,
            "meal_type_id": meal_type_id,
            "menu_type_id": menu_type_id,
            "agrupamiento": agrupamiento,
            "condition": condition,
            "status": status,
        },
        formato,
        None,
    )


@summaries_api_bp.route("/overview", methods=["GET"])
@api_permission_required("summary_delivery_index")
def get_summaries_overview():
    """GET /api/summaries/overview — panel de reportes en un solo _select.

    Solo Alimentación. ``agrupamiento`` acá es solo la evolución (dia|semana|mes).
    """
    try:
        sector_id = parse_int(request.args.get("sector_id") or request.args.get("sector"))
    except ValueError:
        return api_error("bad_request", "Parámetro sector_id inválido.", 400)

    filters, formato, error = _summary_query()
    if error is not None:
        return error
    if formato == "csv":
        return api_error(
            "bad_request",
            "El overview no exporta CSV. Usá /requests, /authorizations o /deliveries.",
            400,
        )

    evolution_grouping = filters.pop("agrupamiento") or "dia"
    if evolution_grouping not in _EVOLUTION_AGRUPAMIENTOS:
        return api_error(
            "bad_request",
            "Agrupamiento de evolución inválido. Usá dia, semana o mes.",
            400,
        )

    overview = SummaryService.get_overview(
        sector_id=sector_id,
        evolution_grouping=evolution_grouping,
        **filters,
    )
    return jsonify(overview), 200


@summaries_api_bp.route("/requests", methods=["GET"])
@api_permission_required("summary_request_index")
def get_requests_summary():
    """GET /api/summaries/requests — resumen de viandas solicitadas."""
    user = g.api_user
    role_name = role_name_of(user)

    # El permiso ya dejó entrar. Si es jefe, el resumen es solo de su sector.
    if role_name == ROLE_JEFE_DE_SERVICIO:
        if not user.sector_id:
            return api_error(
                "forbidden",
                "El Jefe de Servicio no tiene sector asignado.",
                403,
            )
        sector_id = user.sector_id
    else:
        try:
            sector_id = parse_int(request.args.get("sector_id") or request.args.get("sector"))
        except ValueError:
            return api_error("bad_request", "Parámetro sector_id inválido.", 400)

    filters, formato, error = _summary_query()
    if error is not None:
        return error
    summary = SummaryService.get_requests_summary(sector_id=sector_id, **filters)
    return _respond(summary, "resumen-pedidos.csv", formato)


@summaries_api_bp.route("/authorizations", methods=["GET"])
@api_permission_required("authorization_index")
def get_authorizations_summary():
    """GET /api/summaries/authorizations — resumen solicitados vs. autorizados."""
    try:
        sector_id = parse_int(request.args.get("sector_id") or request.args.get("sector"))
    except ValueError:
        return api_error("bad_request", "Parámetro sector_id inválido.", 400)
    filters, formato, error = _summary_query()
    if error is not None:
        return error
    summary = SummaryService.get_authorizations_summary(sector_id=sector_id, **filters)
    return _respond(summary, "resumen-autorizaciones.csv", formato)


@summaries_api_bp.route("/deliveries", methods=["GET"])
@api_permission_required("summary_delivery_index")
def get_deliveries_summary():
    """GET /api/summaries/deliveries — resumen autorizados vs. entregados."""
    try:
        sector_id = parse_int(request.args.get("sector_id") or request.args.get("sector"))
    except ValueError:
        return api_error("bad_request", "Parámetro sector_id inválido.", 400)
    filters, formato, error = _summary_query()
    if error is not None:
        return error
    summary = SummaryService.get_deliveries_summary(sector_id=sector_id, **filters)
    return _respond(summary, "resumen-entregas.csv", formato)
