"""API REST de pedidos (solicitudes de viandas)."""

from datetime import date
from flask import Blueprint, g, jsonify, request, url_for

from core.constants.roles import ROLE_JEFE_DE_SERVICIO
from core.exceptions.order import (
    OrderConflictError,
    OrderCutoffError,
    OrderForbiddenError,
    OrderNotFoundError,
    OrderValidationError,
)
from core.services.order_service import OrderService
from core.services.system_setting_service import SystemSettingService
from core.utils.dates import parse_api_date, parse_optional_date
from core.validators.order_validator import OrderCreateDTO
from web.helpers.jwt_auth import api_permission_required, role_name_of

request_api_bp = Blueprint('request_api', __name__, url_prefix='/api/requests')


def _api_error(code: str, message: str, status: int, fields: dict | None = None):
    payload = {"error": {"code": code, "message": message}}
    if fields:
        payload["error"]["fields"] = fields
    return jsonify(payload), status


def _cutoff_error(dates: list[date]):
    """400 con las fechas cuyo corte ya pasó. No se guarda ningún día del lote."""
    return _api_error(
        "bad_request",
        "Hay fechas cuyo horario de corte ya pasó.",
        400,
        {"dates": [day.isoformat() for day in dates]},
    )


def _jefe_sector_id():
    """Sector del jefe, o None si el usuario no es jefe.

    El permiso ya dejó entrar. Acá solo se recorta el recurso: un jefe
    sin sector no puede operar, y el resto ve el pedido que el permiso
    le habilita.
    """
    user = g.api_user
    if role_name_of(user) != ROLE_JEFE_DE_SERVICIO:
        return None, None
    if not user.sector_id:
        return None, _api_error(
            "forbidden",
            "El Jefe de Servicio no tiene sector asignado.",
            403,
        )
    return user.sector_id, None


@request_api_bp.route('', methods=['GET'])
@request_api_bp.route('/', methods=['GET'])
@api_permission_required("order_index")
def list_requests():
    """GET /api/requests — listar pedidos con filtros y paginación."""
    sector_id, error = _jefe_sector_id()
    if error is not None:
        return error

    status_filter = request.args.get("status")
    s_date = parse_optional_date(request.args.get("start_date"))
    e_date = parse_optional_date(request.args.get("end_date"))
    meal_type_id = request.args.get("meal_type_id", type=int)
    menu_type_id = request.args.get("menu_type_id", type=int)

    filtered = []
    for o in OrderService.list_orders(sector_id=sector_id):
        status = OrderService.get_order_status(o)
        if status_filter and status.lower() != status_filter.lower():
            continue

        reqs = o.requests
        if s_date:
            reqs = [r for r in reqs if r.meal_date >= s_date]
        if e_date:
            reqs = [r for r in reqs if r.meal_date <= e_date]
        if meal_type_id:
            reqs = [r for r in reqs if r.meal_type_id == meal_type_id]
        if menu_type_id:
            reqs = [r for r in reqs if r.menu_type_id == menu_type_id]

        if (s_date or e_date or meal_type_id or menu_type_id) and not reqs:
            continue

        filtered.append(OrderService.serialize_order_summary(o, reqs))

    page = max(1, request.args.get("page", 1, type=int))
    max_pp = SystemSettingService.get_items_per_page()
    req_pp = request.args.get("per_page", type=int)
    per_page = req_pp if (req_pp and 1 <= req_pp <= max_pp) else max_pp

    total = len(filtered)
    start_idx = (page - 1) * per_page

    return jsonify({
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": max(1, (total + per_page - 1) // per_page),
        "data": filtered[start_idx:start_idx + per_page]
    }), 200


def _extract_meal_data_and_dates(body: dict):
    raw_date = body.get("date") or body.get("fecha")
    start_date = parse_optional_date(body.get("start_date")) or parse_optional_date(raw_date)
    end_date = parse_optional_date(body.get("end_date")) or parse_optional_date(raw_date) or start_date

    raw_excluded = (
        body.get("excluded_dates")
        or body.get("exclude_dates")
        or body.get("fechas_excluidas")
        or []
    )
    excluded_dates: set[date] = set()
    if isinstance(raw_excluded, list):
        for item in raw_excluded:
            if item is not None:
                parsed = parse_optional_date(str(item))
                if parsed:
                    excluded_dates.add(parsed)

    meal_data = body.get("meal_data")
    raw_requests = body.get("requests")

    if not meal_data and isinstance(raw_requests, list):
        meal_data = {}
        dates = []
        for r in raw_requests:
            if not isinstance(r, dict):
                continue
            m_id = str(r.get("meal_type_id"))
            p_id = r.get("person_id") or r.get("personnel_id")
            if p_id is not None:
                try:
                    meal_data.setdefault(m_id, []).append(int(p_id))
                except (ValueError, TypeError):
                    pass
            if r.get("meal_date"):
                d = parse_optional_date(str(r["meal_date"]))
                if d:
                    dates.append(d)
        if dates and not start_date:
            start_date = min(dates)
        if dates and not end_date:
            end_date = max(dates)

    if not meal_data:
        meal_data = {}

    return start_date, end_date, meal_data, excluded_dates


@request_api_bp.route('', methods=['POST'])
@request_api_bp.route('/', methods=['POST'])
@api_permission_required("order_new")
def create_request():
    """POST /api/requests — crear uno o más pedidos atómicos (uno por fecha) con sus viandas."""
    body = request.get_json(silent=True)
    if body is None:
        return _api_error("invalid_json", "No se enviaron datos JSON válidos.", 400)
    if not isinstance(body, dict):
        return _api_error("bad_request", "Datos de entrada inválidos.", 400)

    user = g.api_user
    if not user.sector_id:
        return _api_error("forbidden", "El usuario no pertenece a un sector.", 403)

    try:
        start_date, end_date, meal_data, excluded_dates = _extract_meal_data_and_dates(body)

        if not start_date or not end_date:
            return _api_error("bad_request", "Las fechas del pedido son requeridas.", 400)

        load_date = parse_optional_date(body.get("load_date")) or start_date or date.today()
        order_dto = OrderCreateDTO(load_date=load_date, service_chief_id=user.id, sector_id=user.sector_id)

        orders = OrderService.create_orders_for_period(
            order_dto=order_dto,
            start_date=start_date,
            end_date=end_date,
            meal_data=meal_data,
            excluded_dates=excluded_dates,
        )
        first_order = orders[0]
        return jsonify({
            "message": "Pedido creado exitosamente." if len(orders) == 1 else f"Se crearon {len(orders)} pedidos exitosamente.",
            "id": first_order.id,
            "ids": [o.id for o in orders],
            "orders": [
                {
                    "id": o.id,
                    "date": o.load_date.isoformat(),
                    "status": OrderService.get_order_status(o),
                    "updated_at": o.updated_at.isoformat() if o.updated_at else None,
                }
                for o in orders
            ],
            "status": OrderService.get_order_status(first_order),
            "updated_at": first_order.updated_at.isoformat() if first_order.updated_at else None,
        }), 201, {"Location": url_for("request_api.get_request", request_id=first_order.id)}

    except OrderCutoffError as e:
        return _cutoff_error(e.dates)
    except OrderConflictError as e:
        return _api_error("conflict", str(e), 409, fields=e.fields)
    except OrderForbiddenError as e:
        return _api_error("forbidden", str(e), 403)
    except OrderNotFoundError as e:
        return _api_error("not_found", str(e), 404)
    except OrderValidationError as e:
        status = getattr(e, "status_code", 422)
        code = "bad_request" if status == 400 else "validation_error"
        return _api_error(code, str(e), status, e.errors if isinstance(e.errors, dict) else {"general": str(e)})
    except (ValueError, KeyError) as e:
        return _api_error("bad_request", str(e), 400)


@request_api_bp.route('/<int:request_id>', methods=['GET'])
@api_permission_required("order_show")
def get_request(request_id):
    """GET /api/requests/{request_id} — detalle completo de un pedido."""
    sector_id, error = _jefe_sector_id()
    if error is not None:
        return error
    order = OrderService.get_with_full_details(request_id)
    if not order:
        return _api_error("not_found", "Pedido no encontrado.", 404)
    if sector_id is not None and order.sector_id != sector_id:
        return _api_error("forbidden", "No tiene permisos para ver pedidos de otro sector.", 403)

    return jsonify(OrderService.serialize_order_detail(order)), 200


@request_api_bp.route('/<int:request_id>', methods=['PUT'])
@api_permission_required("order_update")
def update_request(request_id):
    """PUT /api/requests/{request_id} — modificar viandas de un pedido Confirmado."""
    body = request.get_json(silent=True)
    if body is None:
        return _api_error("invalid_json", "Datos JSON requeridos.", 400)
    if not isinstance(body, dict):
        return _api_error("bad_request", "Datos de entrada inválidos.", 400)

    try:
        start_date, end_date, meal_data, _ = _extract_meal_data_and_dates(body)

        sector_id, error = _jefe_sector_id()
        if error is not None:
            return error

        if not start_date or not end_date:
            existing = OrderService.get_by_id(request_id)
            if existing is not None:
                start_date = start_date or existing.load_date
                end_date = end_date or start_date

        if not start_date or not end_date:
            return _api_error("bad_request", "Las fechas del pedido son requeridas.", 400)

        order = OrderService.update_order(
            order_id=request_id,
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_data=meal_data
        )
        return jsonify({
            "message": "Pedido modificado exitosamente.",
            "id": order.id,
            "status": OrderService.get_order_status(order),
            "updated_at": order.updated_at.isoformat() if order.updated_at else None,
        }), 200
    except OrderCutoffError as e:
        return _cutoff_error(e.dates)
    except OrderNotFoundError as e:
        return _api_error("not_found", str(e), 404)
    except OrderForbiddenError as e:
        return _api_error("forbidden", str(e), 403)
    except OrderConflictError as e:
        return _api_error("conflict", str(e), 409, fields=e.fields)
    except OrderValidationError as e:
        status = getattr(e, "status_code", 422)
        code = "bad_request" if status == 400 else "validation_error"
        return _api_error(code, str(e), status, e.errors if isinstance(e.errors, dict) else {"general": str(e)})
    except (ValueError, KeyError) as e:
        return _api_error("bad_request", str(e), 400)


@request_api_bp.route('/<int:request_id>', methods=['DELETE'])
@api_permission_required("order_destroy")
def delete_request(request_id):
    """DELETE /api/requests/{request_id} — eliminar un pedido Confirmado."""
    sector_id, error = _jefe_sector_id()
    if error is not None:
        return error
    try:
        OrderService.delete_order(request_id, sector_id)
        return "", 204
    except OrderCutoffError as e:
        return _cutoff_error(e.dates)
    except OrderNotFoundError as e:
        return _api_error("not_found", str(e), 404)
    except OrderForbiddenError as e:
        return _api_error("forbidden", str(e), 403)
    except OrderConflictError as e:
        return _api_error("conflict", str(e), 409)


@request_api_bp.route('/availability', methods=['GET'])
@api_permission_required("order_index")
def check_availability():
    """GET /api/requests/availability — consultar viandas ocupadas por rango de fechas."""
    s_date = parse_optional_date(request.args.get("start_date"))
    e_date = parse_optional_date(request.args.get("end_date"))

    if not s_date or not e_date:
        if request.args.get("start_date") or request.args.get("end_date"):
            return _api_error("bad_request", "Formato de fechas inválido (YYYY-MM-DD).", 400)
        return jsonify({"taken": []}), 200

    return jsonify({"taken": OrderService.get_taken_meals(s_date, e_date)}), 200
