"""API JSON para el Servicio de Alimentación y Sector Comedor (Enunciado §9 y Etapa 2).

Endpoints:
- GET  /api/authorizations                 — Listar pedidos pendientes o autorizados
- GET  /api/authorizations/<request_id>    — Detalle de pedido para su autorización
- PUT  /api/authorizations/<request_id>    — Autorizar solicitudes nominadas
- POST /api/authorizations/<request_id>/reject — Rechazar pedido completo
- GET  /api/authorization-dates            — Fechas del rango con pedidos registrados y conteos
- POST /api/resident-lunches               — Generar almuerzos autorizados de residentes activos
- GET  /api/authorized-meals              — Consultar comidas autorizadas con filtros
- GET  /api/authorized-meals/<person_id>  — Consultar comidas autorizadas para una persona

`formato=csv` en el listado: una fila por persona, mismos filtros, sin paginar.
El rango de fechas es obligatorio y solo lo pide Servicio de Alimentación.
"""

from datetime import date
from flask import Blueprint, Response, g, jsonify, request
from pydantic import ValidationError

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
    ResidentLunchesDTO,
)
from core.constants.roles import ROLE_SERVICIO_ALIMENTACION
from core.utils.csv import generate_csv_bytes
from core.utils.dates import parse_optional_date, format_api_date
from web.helpers.jwt_auth import api_permission_required, role_name_of

authorizations_api_bp = Blueprint("api_authorizations", __name__, url_prefix="/api")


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
@api_permission_required("authorization_index")
def list_authorizations():
    """GET /api/authorizations — listar pedidos pendientes o autorizados."""
    try:
        start_date = parse_optional_date(
            request.args.get("start_date") or request.args.get("fecha_desde")
        )
        end_date = parse_optional_date(
            request.args.get("end_date") or request.args.get("fecha_hasta")
        )
        sector_id = _parse_int(
            request.args.get("sector_id") or request.args.get("sector")
        )
        meal_type_id = _parse_int(
            request.args.get("meal_type_id") or request.args.get("meal_type")
        )
        menu_type_id = _parse_int(
            request.args.get("menu_type_id") or request.args.get("menu_type")
        )
        page = max(1, _parse_int(request.args.get("page")) or 1)
        max_pp = SystemSettingService.get_items_per_page()
        raw_pp = _parse_int(request.args.get("per_page"))
        per_page = raw_pp if (raw_pp and 1 <= raw_pp <= max_pp) else max_pp
    except ValueError:
        return _api_error(
            "bad_request", "Parámetros de filtro o paginación inválidos.", 400
        )

    try:
        data, total = AuthorizationService.list_authorizations(
            start_date=start_date,
            end_date=end_date,
            sector_id=sector_id,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
            condition=request.args.get("condition") or request.args.get("condicion"),
            status=request.args.get("status") or request.args.get("estado"),
            page=page,
            per_page=per_page,
        )
    except AuthorizationValidationError as e:
        return _api_error(
            "bad_request",
            str(e),
            e.status_code,
            fields=e.errors if isinstance(e.errors, dict) else None,
        )

    return (
        jsonify(
            {
                "page": page,
                "per_page": per_page,
                "total": total,
                "total_pages": (
                    max(1, (total + per_page - 1) // per_page) if total else 1
                ),
                "data": data,
            }
        ),
        200,
    )


@authorizations_api_bp.route("/authorizations/<int:request_id>", methods=["GET"])
@api_permission_required("authorization_show")
def get_authorization_detail(request_id: int):
    """GET /api/authorizations/{request_id} — obtener el detalle de un pedido para su autorización."""
    try:
        detail = AuthorizationService.get_order_authorization_detail(request_id)
        return jsonify(detail), 200
    except AuthorizationNotFoundError as e:
        return _api_error("not_found", str(e), 404)


@authorizations_api_bp.route("/authorizations/<int:request_id>", methods=["PUT"])
@api_permission_required("authorization_update")
def authorize_order(request_id: int):
    """PUT /api/authorizations/{request_id} — autorizar o corregir un pedido de forma nominada."""
    body = request.get_json(silent=True)
    if body is None:
        return _api_error("invalid_json", "Cuerpo JSON requerido.", 400)

    raw_updated_at = None
    if isinstance(body, list):
        raw_list = body
    elif isinstance(body, dict):
        raw_list = body.get("authorizations")
        raw_updated_at = body.get("updated_at")
    else:
        return _api_error("bad_request", "Datos de autorización inválidos.", 400)

    if not isinstance(raw_list, list) or not raw_list:
        return _api_error(
            "bad_request",
            "Debe proporcionar una lista de solicitudes a autorizar.",
            400,
        )

    try:
        dto = OrderAuthorizationDTO(authorizations=raw_list, updated_at=raw_updated_at)
        result = AuthorizationService.authorize_order(
            order_id=request_id,
            authorizer_id=g.api_user.id,
            items=dto.authorizations,
            expected_updated_at=dto.updated_at,
        )
        return jsonify(result), 200
    except ValidationError as e:
        return _api_error(
            "bad_request",
            "Datos de autorización inválidos.",
            400,
            fields={"authorizations": e.errors(include_context=False, include_input=False)},
        )
    except AuthorizationNotFoundError as e:
        return _api_error("not_found", str(e), 404)
    except AuthorizationConflictError as e:
        return _api_error("conflict", str(e), 409)
    except AuthorizationValidationError as e:
        return _api_error(
            "bad_request" if e.status_code == 400 else "validation_error",
            str(e),
            e.status_code,
            fields=e.errors if isinstance(e.errors, dict) else None,
        )
    except AuthorizationForbiddenError as e:
        return _api_error("forbidden", str(e), 403)


@authorizations_api_bp.route(
    "/authorizations/<int:request_id>/reject", methods=["POST"]
)
@api_permission_required("authorization_reject")
def reject_order(request_id: int):
    """POST /api/authorizations/{request_id}/reject — rechazar un pedido completo con motivo obligatorio."""
    if not request.get_data(cache=True).strip():
        return _api_error(
            "bad_request",
            "El motivo del rechazo es obligatorio.",
            400,
            fields={"reason": "Campo requerido."},
        )

    body = request.get_json(silent=True)
    if body is None:
        return _api_error("invalid_json", "No se enviaron datos JSON válidos.", 400)
    if not isinstance(body, dict):
        return _api_error("bad_request", "Datos inválidos.", 400)

    try:
        dto = OrderRejectDTO(**body)
        result = AuthorizationService.reject_order(
            order_id=request_id,
            authorizer_id=g.api_user.id,
            reason=dto.reason,
        )
        return jsonify(result), 200
    except ValidationError as e:
        return _api_error(
            "bad_request",
            "El motivo del rechazo es obligatorio.",
            400,
            fields={"reason": e.errors(include_context=False, include_input=False)},
        )
    except AuthorizationValidationError as e:
        return _api_error(
            "bad_request",
            str(e),
            e.status_code,
            fields=e.errors if isinstance(e.errors, dict) else None,
        )
    except AuthorizationNotFoundError as e:
        return _api_error("not_found", str(e), 404)
    except AuthorizationConflictError as e:
        return _api_error("conflict", str(e), 409)
    except AuthorizationForbiddenError as e:
        return _api_error("forbidden", str(e), 403)


@authorizations_api_bp.route("/authorized-meals", methods=["GET"])
@authorizations_api_bp.route("/authorized-meals/", methods=["GET"])
@api_permission_required("authorized_meal_index")
def list_authorized_meals():
    """GET /api/authorized-meals — consultar comidas autorizadas por fecha, DNI, sector o comida."""

    formato = (request.args.get("formato") or "").strip().lower()
    if formato and formato != "csv":
        return _api_error("bad_request", "Formato inválido. Usá csv.", 400)

    fecha_str = request.args.get("fecha") or request.args.get("date")
    dni = request.args.get("dni")
    name = (
        request.args.get("nombre")
        or request.args.get("name")
        or request.args.get("nya")
    )
    sector_id_str = request.args.get("sector_id") or request.args.get("sector")
    meal_type_id_str = request.args.get("meal_type_id") or request.args.get("meal_type")

    if formato == "csv":
        if role_name_of(g.api_user) != ROLE_SERVICIO_ALIMENTACION:
            return _api_error(
                "forbidden",
                "Solo el Servicio de Alimentación puede exportar las comidas autorizadas.",
                403,
            )
        try:
            start_date = parse_optional_date(
                request.args.get("start_date") or request.args.get("fecha_desde")
            )
            end_date = parse_optional_date(
                request.args.get("end_date") or request.args.get("fecha_hasta")
            )
            sector_id = _parse_int(sector_id_str)
            meal_type_id = _parse_int(meal_type_id_str)
        except ValueError:
            return _api_error(
                "bad_request",
                "Formato de filtro o fecha inválido (use YYYY-MM-DD).",
                400,
            )
        if start_date is None or end_date is None:
            return _api_error("bad_request", "El rango de fechas es obligatorio.", 400)
        if end_date < start_date:
            return _api_error("bad_request", "El rango de fechas es inválido.", 400)

        rows = AuthorizationService.export_authorized_meals_rows(
            start_date=start_date,
            end_date=end_date,
            dni=dni,
            name=name,
            sector_id=sector_id,
            meal_type_id=meal_type_id,
        )
        payload = generate_csv_bytes(
            [
                "apellido y nombre",
                "DNI",
                "sector",
                "desayuno",
                "almuerzo",
                "merienda",
                "cena",
                "tipo de menú",
            ],
            rows,
        )
        return Response(
            payload,
            mimetype="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": "attachment; filename=comidas-autorizadas.csv"
            },
        )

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
        page = max(1, _parse_int(request.args.get("page")) or 1)
        max_pp = SystemSettingService.get_items_per_page()
        raw_pp = _parse_int(request.args.get("per_page"))
        per_page = raw_pp if (raw_pp and 1 <= raw_pp <= max_pp) else max_pp
    except ValueError:
        return _api_error(
            "bad_request", "Formato de filtro, fecha o paginación inválido.", 400
        )

    results, total = AuthorizationService.get_authorized_meals(
        specific_date=specific_date,
        dni=dni,
        name=name,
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
                "total_pages": (
                    max(1, (total + per_page - 1) // per_page) if total else 1
                ),
                "data": results,
            }
        ),
        200,
    )


@authorizations_api_bp.route("/authorized-meals/<int:person_id>", methods=["GET"])
@api_permission_required("authorized_meal_show")
def get_authorized_meals_for_person(person_id: int):
    """GET /api/authorized-meals/{person_id} — consultar comidas autorizadas para una persona en una fecha."""
    try:
        meal_date = parse_optional_date(
            request.args.get("fecha") or request.args.get("date"),
            default=date.today(),
        )
    except ValueError:
        return _api_error(
            "bad_request", "Formato de fecha inválido (use YYYY-MM-DD).", 400
        )

    try:
        results = AuthorizationService.get_authorized_meals_for_person(
            person_id=person_id,
            meal_date=meal_date,
        )
        return (
            jsonify(
                {
                    "person_id": person_id,
                    "date": format_api_date(meal_date),
                    "authorized_meals": results,
                }
            ),
            200,
        )
    except AuthorizationNotFoundError as e:
        return _api_error("not_found", str(e), 404)


@authorizations_api_bp.route("/authorization-dates", methods=["GET"])
@authorizations_api_bp.route("/authorization-dates/", methods=["GET"])
@api_permission_required("authorization_index")
def list_authorization_dates():
    """GET /api/authorization-dates — fechas del rango que tienen pedidos registrados."""
    if role_name_of(g.api_user) != ROLE_SERVICIO_ALIMENTACION:
        return _api_error(
            "forbidden",
            "Solo el Servicio de Alimentación puede consultar las fechas con pedidos.",
            403,
        )

    try:
        start_date = parse_optional_date(
            request.args.get("start_date") or request.args.get("fecha_desde")
        )
        end_date = parse_optional_date(
            request.args.get("end_date") or request.args.get("fecha_hasta")
        )
        sector_id = _parse_int(
            request.args.get("sector_id") or request.args.get("sector")
        )
    except ValueError:
        return _api_error(
            "bad_request",
            "Formato de filtro o rango de fechas inválido (use YYYY-MM-DD).",
            400,
        )

    if start_date is None or end_date is None:
        return _api_error(
            "bad_request",
            "El rango de fechas (start_date y end_date) es obligatorio.",
            400,
        )

    if end_date < start_date:
        return _api_error(
            "bad_request",
            "El rango de fechas es inválido: la fecha de fin no puede ser anterior a la fecha de inicio.",
            400,
        )

    try:
        dates_data = AuthorizationService.get_authorization_dates(
            start_date=start_date,
            end_date=end_date,
            sector_id=sector_id,
            status=request.args.get("status") or request.args.get("estado"),
        )
        return jsonify({"data": dates_data}), 200
    except AuthorizationValidationError as e:
        return _api_error(
            "bad_request",
            str(e),
            e.status_code,
            fields=e.errors if isinstance(e.errors, dict) else None,
        )


@authorizations_api_bp.route("/resident-lunches", methods=["POST"])
@authorizations_api_bp.route("/resident-lunches/", methods=["POST"])
@api_permission_required("authorization_update")
def generate_resident_lunches():
    """POST /api/resident-lunches — generar los almuerzos ya autorizados de los residentes activos."""
    if role_name_of(g.api_user) != ROLE_SERVICIO_ALIMENTACION:
        return _api_error(
            "forbidden",
            "Solo el Servicio de Alimentación puede generar los almuerzos de residentes.",
            403,
        )

    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return _api_error(
            "bad_request",
            "Se esperaba un cuerpo JSON con la fecha o rango de fechas.",
            400,
        )

    try:
        dto = ResidentLunchesDTO(**body)
        result = AuthorizationService.generate_resident_lunches(
            authorizer_id=g.api_user.id,
            start_date=dto.start_date,
            end_date=dto.end_date,
            excluded_person_ids=dto.excluded_person_ids,
        )
        return jsonify(result), 200
    except ValidationError as e:
        return _api_error(
            "bad_request",
            "El rango de fechas o los parámetros enviados son inválidos.",
            400,
            fields={"details": e.errors(include_context=False, include_input=False)},
        )
    except AuthorizationValidationError as e:
        return _api_error(
            "bad_request",
            str(e),
            e.status_code,
            fields=e.errors if isinstance(e.errors, dict) else None,
        )
    except AuthorizationForbiddenError as e:
        return _api_error("forbidden", str(e), 403)

