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

from flask import Blueprint, Response, g, jsonify, request
from pydantic import ValidationError

from core.exceptions.authorization import (
    AuthorizationConflictError,
    AuthorizationForbiddenError,
    AuthorizationNotFoundError,
    AuthorizationValidationError,
)
from core.services.authorization_service import AuthorizationService
from core.validators.authorization_validator import (
    OrderAuthorizationDTO,
    OrderRejectDTO,
    ResidentLunchesDTO,
)
from core.constants.roles import ROLE_SERVICIO_ALIMENTACION
from core.utils.csv import generate_csv_bytes
from core.utils.dates import parse_optional_date, format_api_date, today_ar
from web.helpers.api_errors import api_error, body_validation_error, read_json_object
from web.helpers.api_pagination import paginated_json, parse_int, parse_page_args
from web.helpers.jwt_auth import api_permission_required, role_name_of
from web.helpers.query_args import optional_bool

authorizations_api_bp = Blueprint("api_authorizations", __name__, url_prefix="/api")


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
        sector_id = parse_int(request.args.get("sector_id") or request.args.get("sector"))
        meal_type_id = parse_int(request.args.get("meal_type_id") or request.args.get("meal_type"))
        menu_type_id = parse_int(request.args.get("menu_type_id") or request.args.get("menu_type"))
        page, per_page = parse_page_args()
    except ValueError:
        return api_error("bad_request", "Parámetros de filtro o paginación inválidos.", 400)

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
        return api_error(
            "bad_request" if e.status_code == 400 else "validation_error",
            str(e),
            e.status_code,
            fields=e.errors if isinstance(e.errors, dict) else None,
        )

    return paginated_json(data, total, page, per_page)


@authorizations_api_bp.route("/authorizations/<int:request_id>", methods=["GET"])
@api_permission_required("authorization_show")
def get_authorization_detail(request_id: int):
    """GET /api/authorizations/{request_id} — obtener el detalle de un pedido para su
    autorización."""
    try:
        detail = AuthorizationService.get_order_authorization_detail(request_id)
        return jsonify(detail), 200
    except AuthorizationNotFoundError as e:
        return api_error("not_found", str(e), 404)


@authorizations_api_bp.route("/authorizations/<int:request_id>", methods=["PUT"])
@api_permission_required("authorization_update")
def authorize_order(request_id: int):
    """PUT /api/authorizations/{request_id} — autorizar o corregir un pedido de forma nominada."""
    body = request.get_json(silent=True)
    if body is None:
        return api_error("invalid_json", "Cuerpo JSON requerido.", 400)

    raw_updated_at = None
    if isinstance(body, list):
        raw_list = body
    elif isinstance(body, dict):
        raw_list = body.get("authorizations")
        raw_updated_at = body.get("updated_at")
    else:
        return api_error("bad_request", "Datos de autorización inválidos.", 400)

    if not isinstance(raw_list, list) or not raw_list:
        return api_error(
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
        return body_validation_error(e, "Datos de autorización inválidos.")
    except AuthorizationNotFoundError as e:
        return api_error("not_found", str(e), 404)
    except AuthorizationConflictError as e:
        return api_error("conflict", str(e), 409)
    except AuthorizationValidationError as e:
        return api_error(
            "bad_request" if e.status_code == 400 else "validation_error",
            str(e),
            e.status_code,
            fields=e.errors if isinstance(e.errors, dict) else None,
        )
    except AuthorizationForbiddenError as e:
        return api_error("forbidden", str(e), 403)


@authorizations_api_bp.route("/authorizations/<int:request_id>/reject", methods=["POST"])
@api_permission_required("authorization_reject")
def reject_order(request_id: int):
    """POST /api/authorizations/{request_id}/reject — rechazar un pedido completo con motivo
    obligatorio."""
    body, error = read_json_object(not_object_message="Datos inválidos.")
    if error is not None:
        return error

    try:
        dto = OrderRejectDTO(**body)
        result = AuthorizationService.reject_order(
            order_id=request_id,
            authorizer_id=g.api_user.id,
            reason=dto.reason,
        )
        return jsonify(result), 200
    except ValidationError as e:
        return body_validation_error(e, "El motivo del rechazo es obligatorio.")
    except AuthorizationValidationError as e:
        return api_error(
            "bad_request" if e.status_code == 400 else "validation_error",
            str(e),
            e.status_code,
            fields=e.errors if isinstance(e.errors, dict) else None,
        )
    except AuthorizationNotFoundError as e:
        return api_error("not_found", str(e), 404)
    except AuthorizationConflictError as e:
        return api_error("conflict", str(e), 409)
    except AuthorizationForbiddenError as e:
        return api_error("forbidden", str(e), 403)


@authorizations_api_bp.route("/authorized-meals", methods=["GET"])
@authorizations_api_bp.route("/authorized-meals/", methods=["GET"])
@api_permission_required("authorized_meal_index")
def list_authorized_meals():
    """GET /api/authorized-meals — consultar comidas autorizadas (mismos filtros JSON/CSV)."""

    formato = (request.args.get("formato") or "").strip().lower()
    if formato and formato != "csv":
        return api_error("bad_request", "Formato inválido. Usá csv.", 400)

    fecha_str = request.args.get("fecha") or request.args.get("date")
    dni = request.args.get("dni")
    name = request.args.get("nombre") or request.args.get("name") or request.args.get("nya")
    sector_id_str = request.args.get("sector_id") or request.args.get("sector")
    meal_type_id_str = request.args.get("meal_type_id") or request.args.get("meal_type")
    menu_type_id_str = request.args.get("menu_type_id") or request.args.get("menu_type")
    condition_str = request.args.get("condition") or request.args.get("condicion")
    status_str = request.args.get("status") or request.args.get("estado")

    if formato == "csv":
        if role_name_of(g.api_user) != ROLE_SERVICIO_ALIMENTACION:
            return api_error(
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
            sector_id = parse_int(sector_id_str)
            meal_type_id = parse_int(meal_type_id_str)
            menu_type_id = parse_int(menu_type_id_str)
        except ValueError:
            return api_error(
                "bad_request",
                "Formato de filtro o fecha inválido (use YYYY-MM-DD).",
                400,
            )
        if start_date is None or end_date is None:
            return api_error("bad_request", "El rango de fechas es obligatorio.", 400)
        if end_date < start_date:
            return api_error("bad_request", "El rango de fechas es inválido.", 400)

        try:
            rows = AuthorizationService.export_authorized_meals_rows(
                start_date=start_date,
                end_date=end_date,
                dni=dni,
                name=name,
                sector_id=sector_id,
                meal_type_id=meal_type_id,
                menu_type_id=menu_type_id,
                condition=condition_str,
                status=status_str,
            )
        except AuthorizationValidationError as e:
            return api_error(
                "bad_request" if e.status_code == 400 else "validation_error",
                str(e),
                e.status_code,
                fields=e.errors if isinstance(e.errors, dict) else None,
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
            headers={"Content-Disposition": "attachment; filename=comidas-autorizadas.csv"},
        )

    # "400 si no se envía ningún filtro, para evitar traer todo el sistema de una."
    if not any(
        [
            fecha_str,
            dni,
            name,
            sector_id_str,
            meal_type_id_str,
            menu_type_id_str,
            condition_str,
        ]
    ):
        return api_error(
            "filter_required",
            "Debe especificar al menos un parámetro de filtro (fecha, dni, nombre, sector, tipo "
            "de comida, menú o condición).",
            400,
        )

    try:
        specific_date = parse_optional_date(fecha_str)
        sector_id = parse_int(sector_id_str)
        meal_type_id = parse_int(meal_type_id_str)
        menu_type_id = parse_int(menu_type_id_str)
        page, per_page = parse_page_args()
    except ValueError:
        return api_error("bad_request", "Formato de filtro, fecha o paginación inválido.", 400)

    # El kiosco pide pending_only=1 para no traer viandas ya entregadas.
    pending_only = optional_bool("pending_only") is True

    try:
        results, total = AuthorizationService.get_authorized_meals(
            specific_date=specific_date,
            dni=dni,
            name=name,
            sector_id=sector_id,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
            condition=condition_str,
            pending_only=pending_only,
            page=page,
            per_page=per_page,
        )
    except AuthorizationValidationError as e:
        return api_error(
            "bad_request" if e.status_code == 400 else "validation_error",
            str(e),
            e.status_code,
            fields=e.errors if isinstance(e.errors, dict) else None,
        )

    return paginated_json(results, total, page, per_page)


@authorizations_api_bp.route("/authorized-meals/<int:person_id>", methods=["GET"])
@api_permission_required("authorized_meal_show")
def get_authorized_meals_for_person(person_id: int):
    """GET /api/authorized-meals/{person_id} — consultar comidas autorizadas para una persona en una
    fecha."""
    try:
        meal_date = parse_optional_date(
            request.args.get("fecha") or request.args.get("date"),
            default=today_ar(),
        )
    except ValueError:
        return api_error("bad_request", "Formato de fecha inválido (use YYYY-MM-DD).", 400)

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
        return api_error("not_found", str(e), 404)


@authorizations_api_bp.route("/authorization-dates", methods=["GET"])
@authorizations_api_bp.route("/authorization-dates/", methods=["GET"])
@api_permission_required("authorization_index")
def list_authorization_dates():
    """GET /api/authorization-dates — fechas del rango que tienen pedidos registrados."""
    if role_name_of(g.api_user) != ROLE_SERVICIO_ALIMENTACION:
        return api_error(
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
        sector_id = parse_int(request.args.get("sector_id") or request.args.get("sector"))
    except ValueError:
        return api_error(
            "bad_request",
            "Formato de filtro o rango de fechas inválido (use YYYY-MM-DD).",
            400,
        )

    if start_date is None or end_date is None:
        return api_error(
            "bad_request",
            "El rango de fechas (start_date y end_date) es obligatorio.",
            400,
        )

    if end_date < start_date:
        return api_error(
            "bad_request",
            "El rango de fechas es inválido: la fecha de fin no puede ser anterior a la fecha de "
            "inicio.",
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
        return api_error(
            "bad_request" if e.status_code == 400 else "validation_error",
            str(e),
            e.status_code,
            fields=e.errors if isinstance(e.errors, dict) else None,
        )


@authorizations_api_bp.route("/resident-lunches", methods=["POST"])
@authorizations_api_bp.route("/resident-lunches/", methods=["POST"])
@api_permission_required("authorization_update")
def generate_resident_lunches():
    """POST /api/resident-lunches — generar los almuerzos ya autorizados de los residentes
    activos."""
    if role_name_of(g.api_user) != ROLE_SERVICIO_ALIMENTACION:
        return api_error(
            "forbidden",
            "Solo el Servicio de Alimentación puede generar los almuerzos de residentes.",
            403,
        )

    body, error = read_json_object(
        invalid_json_message="Se esperaba un cuerpo JSON con la fecha o rango de fechas.",
        not_object_message="Se esperaba un cuerpo JSON con la fecha o rango de fechas.",
    )
    if error is not None:
        return error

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
        return body_validation_error(
            e,
            "El rango de fechas o los parámetros enviados son inválidos.",
        )
    except AuthorizationValidationError as e:
        return api_error(
            "bad_request" if e.status_code == 400 else "validation_error",
            str(e),
            e.status_code,
            fields=e.errors if isinstance(e.errors, dict) else None,
        )
    except AuthorizationForbiddenError as e:
        return api_error("forbidden", str(e), 403)
