"""API JSON para el Servicio de Alimentación y Sector Comedor (Enunciado §9).

Endpoints:
- GET  /api/authorizations                 — Listar pedidos pendientes o autorizados
- GET  /api/authorizations/<request_id>    — Detalle de pedido para su autorización
- PUT  /api/authorizations/<request_id>    — Autorizar solicitudes nominadas
- POST /api/authorizations/<request_id>/reject — Rechazar pedido completo
- GET  /api/authorized-meals              — Consultar comidas autorizadas con filtros
- GET  /api/authorized-meals/<person_id>  — Consultar comidas autorizadas para una persona
"""

from datetime import date
from flask import Blueprint, g, jsonify, request
from pydantic import ValidationError

from core.constants.roles import (
    ROLE_SECTOR_COMEDOR,
    ROLE_SERVICIO_ALIMENTACION,
)
from core.exceptions.authorization import (
    AuthorizationConflictError,
    AuthorizationForbiddenError,
    AuthorizationNotFoundError,
    AuthorizationValidationError,
)
from core.services.authorization_service import AuthorizationService
from core.services.system_setting_service import SystemSettingService
from core.validators.authorization_validator import (
    OrderAuthorizationDTO,
    OrderRejectDTO,
)
from core.utils.dates import parse_optional_date, format_api_date
from web.helpers.jwt_auth import api_roles_required

authorizations_api_bp = Blueprint("api_authorizations", __name__, url_prefix="/api")

_AUTH_MANAGEMENT_ROLES = (ROLE_SERVICIO_ALIMENTACION,)
_AUTH_MEALS_ROLES = (ROLE_SECTOR_COMEDOR, ROLE_SERVICIO_ALIMENTACION)


def _api_error(code: str, message: str, status: int, fields: dict | None = None):
    payload = {"error": {"code": code, "message": message}}
    if fields:
        payload["error"]["fields"] = fields
    return jsonify(payload), status


def _parse_int(value: str | None) -> int | None:
    if not value or not value.strip():
        return None
    return int(value.strip())


@authorizations_api_bp.route("/authorizations", methods=["GET"])
@authorizations_api_bp.route("/authorizations/", methods=["GET"])
@api_roles_required(*_AUTH_MANAGEMENT_ROLES)
def list_authorizations():
    """GET /api/authorizations — listar pedidos pendientes o autorizados."""
    try:
        start_date = parse_optional_date(request.args.get("start_date") or request.args.get("fecha_desde"))
        end_date = parse_optional_date(request.args.get("end_date") or request.args.get("fecha_hasta"))
        sector_id = _parse_int(request.args.get("sector_id") or request.args.get("sector"))
        meal_type_id = _parse_int(request.args.get("meal_type_id") or request.args.get("meal_type"))
        menu_type_id = _parse_int(request.args.get("menu_type_id") or request.args.get("menu_type"))
        page = max(1, _parse_int(request.args.get("page")) or 1)
        max_pp = SystemSettingService.get_items_per_page()
        raw_pp = _parse_int(request.args.get("per_page"))
        per_page = raw_pp if (raw_pp and 1 <= raw_pp <= max_pp) else max_pp
    except ValueError:
        return _api_error("bad_request", "Parámetros de filtro o paginación inválidos.", 400)

    data, total = AuthorizationService.list_authorizations(
        start_date=start_date,
        end_date=end_date,
        sector_id=sector_id,
        meal_type_id=meal_type_id,
        menu_type_id=menu_type_id,
        status=request.args.get("status") or request.args.get("estado"),
        page=page,
        per_page=per_page,
    )

    return jsonify({
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": max(1, (total + per_page - 1) // per_page) if total else 1,
        "data": data,
    }), 200


@authorizations_api_bp.route("/authorizations/<int:request_id>", methods=["GET"])
@api_roles_required(*_AUTH_MANAGEMENT_ROLES)
def get_authorization_detail(request_id: int):
    """GET /api/authorizations/{request_id} — obtener el detalle de un pedido para su autorización."""
    try:
        detail = AuthorizationService.get_order_authorization_detail(request_id)
        return jsonify(detail), 200
    except AuthorizationNotFoundError as e:
        return _api_error("not_found", str(e), 404)
    except Exception as e:
        return _api_error("internal_error", f"Error interno: {str(e)}", 500)


@authorizations_api_bp.route("/authorizations/<int:request_id>", methods=["PUT"])
@api_roles_required(*_AUTH_MANAGEMENT_ROLES)
def authorize_order(request_id: int):
    """PUT /api/authorizations/{request_id} — autorizar un pedido de forma nominada."""
    body = request.get_json(silent=True)
    if body is None:
        return _api_error("invalid_json", "Cuerpo JSON requerido.", 400)
    if isinstance(body, list):
        raw_list = body
    elif isinstance(body, dict):
        raw_list = body.get("authorizations")
    else:
        return _api_error("validation_error", "Datos de autorización inválidos.", 422)
    if not isinstance(raw_list, list) or not raw_list:
        return _api_error("validation_error", "Debe proporcionar una lista de solicitudes a autorizar.", 422)

    try:
        dto = OrderAuthorizationDTO(authorizations=raw_list)
        result = AuthorizationService.authorize_order(
            order_id=request_id,
            authorizer_id=g.api_user.id,
            items=dto.authorizations,
        )
        return jsonify(result), 200
    except ValidationError as e:
        return _api_error("validation_error", "Datos de autorización inválidos.", 422, fields={"authorizations": e.errors()})
    except AuthorizationNotFoundError as e:
        return _api_error("not_found", str(e), 404)
    except AuthorizationConflictError as e:
        return _api_error("conflict", str(e), 409)
    except AuthorizationValidationError as e:
        return _api_error("validation_error", str(e), 422, fields=e.errors if isinstance(e.errors, dict) else None)
    except AuthorizationForbiddenError as e:
        return _api_error("forbidden", str(e), 403)
    except Exception as e:
        return _api_error("internal_error", f"Error interno: {str(e)}", 500)


@authorizations_api_bp.route("/authorizations/<int:request_id>/reject", methods=["POST"])
@api_roles_required(*_AUTH_MANAGEMENT_ROLES)
def reject_order(request_id: int):
    """POST /api/authorizations/{request_id}/reject — rechazar un pedido completo."""
    # El motivo es opcional: sin cuerpo se rechaza igual. Un cuerpo ilegible no.
    if not request.get_data(cache=True).strip():
        body = {}
    else:
        body = request.get_json(silent=True)
        if body is None:
            return _api_error("invalid_json", "No se enviaron datos JSON válidos.", 400)
        if not isinstance(body, dict):
            return _api_error("validation_error", "Datos inválidos.", 422)
    reason = body.get("reason")

    try:
        if reason:
            dto = OrderRejectDTO(reason=reason)
            reason = dto.reason

        result = AuthorizationService.reject_order(
            order_id=request_id,
            authorizer_id=g.api_user.id,
            reason=reason,
        )
        return jsonify(result), 200
    except ValidationError as e:
        return _api_error("validation_error", "Datos inválidos.", 422, fields={"reason": e.errors()})
    except AuthorizationNotFoundError as e:
        return _api_error("not_found", str(e), 404)
    except AuthorizationConflictError as e:
        return _api_error("conflict", str(e), 409)
    except AuthorizationForbiddenError as e:
        return _api_error("forbidden", str(e), 403)
    except Exception as e:
        return _api_error("internal_error", f"Error interno: {str(e)}", 500)


@authorizations_api_bp.route("/authorized-meals", methods=["GET"])
@authorizations_api_bp.route("/authorized-meals/", methods=["GET"])
@api_roles_required(*_AUTH_MEALS_ROLES)
def list_authorized_meals():
    """GET /api/authorized-meals — consultar comidas autorizadas por fecha, DNI, sector o comida."""
    fecha_str = request.args.get("fecha") or request.args.get("date")
    dni = request.args.get("dni")
    name = request.args.get("nombre") or request.args.get("name") or request.args.get("nya")
    sector_id_str = request.args.get("sector_id") or request.args.get("sector")
    meal_type_id_str = request.args.get("meal_type_id") or request.args.get("meal_type")

    # "400 si no se envía ningún filtro, para evitar traer todo el sistema de una."
    if not any([fecha_str, dni, name, sector_id_str, meal_type_id_str]):
        return _api_error(
            "filter_required",
            "Debe especificar al menos un parámetro de filtro (fecha, dni, nombre, sector o tipo de comida).",
            400,
        )

    try:
        specific_date = parse_optional_date(fecha_str)
        sector_id = _parse_int(sector_id_str)
        meal_type_id = _parse_int(meal_type_id_str)
    except ValueError:
        return _api_error("bad_request", "Formato de filtro o fecha inválido (use YYYY-MM-DD).", 400)

    results = AuthorizationService.get_authorized_meals(
        specific_date=specific_date,
        dni=dni,
        name=name,
        sector_id=sector_id,
        meal_type_id=meal_type_id,
    )

    return jsonify({"data": results}), 200


@authorizations_api_bp.route("/authorized-meals/<int:person_id>", methods=["GET"])
@api_roles_required(*_AUTH_MEALS_ROLES)
def get_authorized_meals_for_person(person_id: int):
    """GET /api/authorized-meals/{person_id} — consultar comidas autorizadas para una persona en una fecha."""
    try:
        meal_date = parse_optional_date(
            request.args.get("fecha") or request.args.get("date"),
            default=date.today(),
        )
    except ValueError:
        return _api_error("bad_request", "Formato de fecha inválido (use YYYY-MM-DD).", 400)

    try:
        results = AuthorizationService.get_authorized_meals_for_person(
            person_id=person_id,
            meal_date=meal_date,
        )
        return jsonify({
            "person_id": person_id,
            "date": format_api_date(meal_date),
            "authorized_meals": results,
        }), 200
    except AuthorizationNotFoundError as e:
        return _api_error("not_found", str(e), 404)
    except Exception as e:
        return _api_error("internal_error", f"Error interno: {str(e)}", 500)

