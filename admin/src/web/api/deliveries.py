"""API JSON para el Sector Comedor y registro de entregas.

Endpoints:
- GET  /api/deliveries            — Listar entregas realizadas
- POST /api/deliveries            — Registrar la entrega de una o más comidas
- GET  /api/deliveries/<delivery_id> — Detalle completo de una entrega
- GET  /api/deliveries/summary    — Resumen de entregas de una fecha o tipo de comida
"""

from datetime import date
from flask import Blueprint, g, jsonify, request, url_for
from pydantic import ValidationError

from core.exceptions.delivery import (
    DeliveryConflictError,
    DeliveryForbiddenError,
    DeliveryNotFoundError,
    DeliveryValidationError,
)
from core.services.delivery_service import DeliveryService
from core.services.system_setting_service import SystemSettingService
from core.validators.delivery_validator import DeliveryCreateDTO
from core.utils.dates import parse_optional_date
from web.helpers.jwt_auth import api_permission_required

deliveries_api_bp = Blueprint("api_deliveries", __name__, url_prefix="/api/deliveries")


def _api_error(code: str, message: str, status: int, fields: dict | None = None):
    payload = {"error": {"code": code, "message": message}}
    if fields:
        payload["error"]["fields"] = fields
    return jsonify(payload), status


def _parse_int(value: str | None) -> int | None:
    if not value or not value.strip():
        return None
    return int(value.strip())


@deliveries_api_bp.route("", methods=["GET"])
@deliveries_api_bp.route("/", methods=["GET"])
@api_permission_required("delivery_index")
def list_deliveries():
    """GET /api/deliveries — listar entregas registradas."""
    try:
        delivery_date = parse_optional_date(request.args.get("date") or request.args.get("fecha"))
        sector_id = _parse_int(request.args.get("sector_id") or request.args.get("sector"))
        meal_type_id = _parse_int(request.args.get("meal_type_id") or request.args.get("meal_type"))
        page = max(1, _parse_int(request.args.get("page")) or 1)
        max_pp = SystemSettingService.get_items_per_page()
        raw_pp = _parse_int(request.args.get("per_page"))
        per_page = raw_pp if (raw_pp and 1 <= raw_pp <= max_pp) else max_pp
    except ValueError:
        return _api_error(
            "bad_request",
            "Parámetros de filtro o fecha inválidos (use YYYY-MM-DD).",
            400,
        )

    data, total = DeliveryService.list_deliveries(
        delivery_date=delivery_date,
        sector_id=sector_id,
        meal_type_id=meal_type_id,
        page=page,
        per_page=per_page,
    )

    return (
        jsonify(
            {
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": (max(1, (total + per_page - 1) // per_page) if total else 1),
                "data": data,
            }
        ),
        200,
    )


@deliveries_api_bp.route("/summary", methods=["GET"])
@api_permission_required("delivery_index")
def get_deliveries_summary():
    """GET /api/deliveries/summary — resumen de comidas autorizadas vs. entregadas."""
    try:
        target_date = parse_optional_date(
            request.args.get("date") or request.args.get("fecha"),
            default=date.today(),
        )
        sector_id = _parse_int(request.args.get("sector_id") or request.args.get("sector"))
        meal_type_id = _parse_int(request.args.get("meal_type_id") or request.args.get("meal_type"))
    except ValueError:
        return _api_error(
            "bad_request",
            "Parámetros de filtro o fecha inválidos (use YYYY-MM-DD).",
            400,
        )

    summary = DeliveryService.get_deliveries_summary(
        target_date=target_date,
        meal_type_id=meal_type_id,
        sector_id=sector_id,
    )

    return jsonify(summary), 200


@deliveries_api_bp.route("/<int:delivery_id>", methods=["GET"])
@api_permission_required("delivery_show")
def get_delivery(delivery_id: int):
    """GET /api/deliveries/{delivery_id} — detalle completo de una entrega."""
    try:
        detail = DeliveryService.get_delivery_detail(delivery_id)
        return jsonify(detail), 200
    except DeliveryNotFoundError as e:
        return _api_error("not_found", str(e), 404)


@deliveries_api_bp.route("", methods=["POST"])
@deliveries_api_bp.route("/", methods=["POST"])
@api_permission_required("delivery_new")
def create_delivery():
    """POST /api/deliveries — registrar la entrega de una o varias comidas autorizadas."""
    body = request.get_json(silent=True)
    if body is None:
        return _api_error("invalid_json", "Cuerpo JSON requerido.", 400)
    if not isinstance(body, dict):
        return _api_error("bad_request", "Datos de entrega inválidos.", 400)

    try:
        dto = DeliveryCreateDTO.model_validate(body)
        results = DeliveryService.create_deliveries(
            user_id=g.api_user.id,
            pickup_person=dto.pickup_person,
            pickup_person_id=dto.pickup_person_id,
            pickup_dni=dto.pickup_dni,
            request_detail_ids=dto.request_detail_ids,
            person_ids=dto.person_ids,
            meal_type_id=dto.meal_type_id,
            meal_date=dto.meal_date,
        )
        headers = {}
        if results:
            headers["Location"] = url_for(
                "api_deliveries.get_delivery",
                delivery_id=results[0]["id"],
            )
        response_payload = {
            "message": f"Se registraron {len(results)} entrega(s) exitosamente.",
            "deliveries": results,
        }
        if len(results) == 1:
            response_payload["delivery"] = results[0]
        return jsonify(response_payload), 201, headers
    except ValidationError as e:
        fields = {}
        for err in e.errors(include_context=False, include_input=False):
            loc = str(err["loc"][0]) if err.get("loc") else "body"
            fields.setdefault(loc, []).append(err.get("type", "validation_error"))
        return _api_error("bad_request", "Datos de entrega inválidos.", 400, fields=fields)
    except DeliveryValidationError as e:
        return _api_error(
            "bad_request" if e.status_code == 400 else "validation_error",
            str(e),
            e.status_code,
            fields=e.errors if isinstance(e.errors, dict) else None,
        )
    except DeliveryConflictError as e:
        return _api_error("conflict", str(e), 409)
    except DeliveryForbiddenError as e:
        return _api_error("forbidden", str(e), 403)
