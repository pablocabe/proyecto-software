"""API REST de pedidos (solicitudes de viandas)."""

from datetime import date

from flask import Blueprint, g, jsonify, request, url_for
from pydantic import ValidationError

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
from core.validators.order_validator import (
    OrderCreateDTO,
    OrderListQueryDTO,
    OrderPayloadDTO,
)
from web.helpers.jwt_auth import api_permission_required, role_name_of

request_api_bp = Blueprint("request_api", __name__, url_prefix="/api/requests")


def _api_error(code: str, message: str, status: int, fields: dict | None = None):
    payload = {"error": {"code": code, "message": message}}
    if fields:
        payload["error"]["fields"] = fields
    return jsonify(payload), status


def _validation_error(error: ValidationError, message: str = "Datos de entrada inválidos."):
    """400 bad_request con fields serializados sin context ni input."""
    fields: dict[str, list[str]] = {}
    for item in error.errors(include_context=False, include_input=False):
        campo = str(item["loc"][0]) if item["loc"] else "body"
        fields.setdefault(campo, []).append(item.get("type") or "validation_error")
    return _api_error("bad_request", message, 400, fields)


def _cutoff_error(dates: list[date]):
    """400 con las fechas cuyo corte ya pasó. No se guarda ningún día del lote."""
    return _api_error(
        "bad_request",
        "Hay fechas cuyo horario de corte ya pasó.",
        400,
        {"dates": [day.isoformat() for day in dates]},
    )


def _json_object_or_error():
    """Lee el body JSON; exige un objeto. Devuelve (body, error_response)."""
    body = request.get_json(silent=True)
    if body is None:
        return None, _api_error("invalid_json", "No se enviaron datos JSON válidos.", 400)
    if not isinstance(body, dict):
        return None, _api_error("bad_request", "Datos de entrada inválidos.", 400)
    return body, None


def _order_domain_error(exc: Exception):
    """Mapea excepciones de dominio de pedidos a respuesta API, o None."""
    if isinstance(exc, OrderCutoffError):
        return _cutoff_error(exc.dates)
    if isinstance(exc, OrderConflictError):
        return _api_error("conflict", str(exc), 409, fields=exc.fields)
    if isinstance(exc, OrderForbiddenError):
        return _api_error("forbidden", str(exc), 403)
    if isinstance(exc, OrderNotFoundError):
        return _api_error("not_found", str(exc), 404)
    if isinstance(exc, OrderValidationError):
        status = getattr(exc, "status_code", 422)
        code = "bad_request" if status == 400 else "validation_error"
        return _api_error(
            code,
            str(exc),
            status,
            exc.errors if isinstance(exc.errors, dict) else {"general": str(exc)},
        )
    return None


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


@request_api_bp.route("", methods=["GET"])
@request_api_bp.route("/", methods=["GET"])
@api_permission_required("order_index")
def list_requests():
    """GET /api/requests — listar pedidos con filtros y paginación."""
    sector_id, error = _jefe_sector_id()
    if error is not None:
        return error

    try:
        filters = OrderListQueryDTO(
            start_date=request.args.get("start_date"),
            end_date=request.args.get("end_date"),
            status=request.args.get("status"),
            meal_type_id=request.args.get("meal_type_id"),
            menu_type_id=request.args.get("menu_type_id"),
            page=request.args.get("page") or 1,
            per_page=request.args.get("per_page"),
        )
    except ValidationError as e:
        return _validation_error(e, "Parámetros de filtro o paginación inválidos.")

    max_pp = SystemSettingService.get_items_per_page()
    per_page = (
        filters.per_page if (filters.per_page and 1 <= filters.per_page <= max_pp) else max_pp
    )

    filtered = []
    for order in OrderService.list_orders(sector_id=sector_id):
        status = OrderService.get_order_status(order)
        # filters.status ya viene normalizado a un valor de ORDER_STATUSES
        if filters.status and status != filters.status:
            continue

        reqs = order.requests
        if filters.start_date:
            reqs = [r for r in reqs if r.meal_date >= filters.start_date]
        if filters.end_date:
            reqs = [r for r in reqs if r.meal_date <= filters.end_date]
        if filters.meal_type_id:
            reqs = [r for r in reqs if r.meal_type_id == filters.meal_type_id]
        if filters.menu_type_id:
            reqs = [r for r in reqs if r.menu_type_id == filters.menu_type_id]

        if (
            filters.start_date or filters.end_date or filters.meal_type_id or filters.menu_type_id
        ) and not reqs:
            continue

        filtered.append(OrderService.serialize_order_summary(order, reqs))

    total = len(filtered)
    start_idx = (filters.page - 1) * per_page

    return (
        jsonify(
            {
                "page": filters.page,
                "per_page": per_page,
                "total": total,
                "total_pages": max(1, (total + per_page - 1) // per_page),
                "data": filtered[start_idx : start_idx + per_page],
            }
        ),
        200,
    )


@request_api_bp.route("", methods=["POST"])
@request_api_bp.route("/", methods=["POST"])
@api_permission_required("order_new")
def create_request():
    """POST /api/requests — crear uno o más pedidos atómicos (uno por fecha) con sus viandas."""
    body, error = _json_object_or_error()
    if error is not None:
        return error

    user = g.api_user
    if not user.sector_id:
        return _api_error("forbidden", "El usuario no pertenece a un sector.", 403)

    try:
        payload = OrderPayloadDTO.model_validate(body)
        if not payload.start_date or not payload.end_date:
            return _api_error(
                "bad_request",
                "Se requiere fecha o rango junto con la periodicidad del pedido.",
                400,
            )

        orders = OrderService.create_orders_for_period(
            order_dto=OrderCreateDTO(
                load_date=payload.start_date,
                service_chief_id=user.id,
                sector_id=user.sector_id,
            ),
            start_date=payload.start_date,
            end_date=payload.end_date,
            meal_data=payload.meal_data,
            excluded_dates=set(payload.excluded_dates),
        )
        first_order = orders[0]
        return (
            jsonify(
                {
                    "message": (
                        "Pedido creado exitosamente."
                        if len(orders) == 1
                        else f"Se crearon {len(orders)} pedidos exitosamente."
                    ),
                    "id": first_order.id,
                    "ids": [o.id for o in orders],
                    "orders": [
                        {
                            "id": o.id,
                            "date": o.load_date.isoformat(),
                            "status": OrderService.get_order_status(o),
                            "updated_at": (o.updated_at.isoformat() if o.updated_at else None),
                        }
                        for o in orders
                    ],
                    "status": OrderService.get_order_status(first_order),
                    "updated_at": (
                        first_order.updated_at.isoformat() if first_order.updated_at else None
                    ),
                }
            ),
            201,
            {"Location": url_for("request_api.get_request", request_id=first_order.id)},
        )
    except ValidationError as e:
        return _validation_error(e)
    except (
        OrderCutoffError,
        OrderConflictError,
        OrderValidationError,
    ) as e:
        return _order_domain_error(e)


@request_api_bp.route("/<int:request_id>", methods=["GET"])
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
        return _api_error(
            "forbidden",
            "No tiene permisos para ver pedidos de otro sector.",
            403,
        )

    return jsonify(OrderService.serialize_order_detail(order)), 200


@request_api_bp.route("/<int:request_id>", methods=["PUT"])
@api_permission_required("order_update")
def update_request(request_id):
    """PUT /api/requests/{request_id} — modificar viandas de un pedido Confirmado."""
    body, error = _json_object_or_error()
    if error is not None:
        return error

    try:
        payload = OrderPayloadDTO.model_validate(body)

        sector_id, error = _jefe_sector_id()
        if error is not None:
            return error

        start_date = payload.start_date
        end_date = payload.end_date
        if not start_date or not end_date:
            existing = OrderService.get_by_id(request_id)
            if existing is not None:
                start_date = start_date or existing.load_date
                end_date = end_date or start_date

        if not start_date or not end_date:
            return _api_error(
                "bad_request",
                "Se requiere fecha o rango junto con la periodicidad del pedido.",
                400,
            )
        # PUT edita un pedido de un día (etapa 2); la carga semanal/mensual es solo en POST.
        if start_date != end_date:
            return _api_error(
                "bad_request",
                "La modificación aplica a un único día; "
                "use POST para cargas semanales o mensuales.",
                400,
            )

        order = OrderService.update_order(
            order_id=request_id,
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_data=payload.meal_data,
        )
        return (
            jsonify(
                {
                    "message": "Pedido modificado exitosamente.",
                    "id": order.id,
                    "status": OrderService.get_order_status(order),
                    "updated_at": (order.updated_at.isoformat() if order.updated_at else None),
                }
            ),
            200,
        )
    except ValidationError as e:
        return _validation_error(e)
    except (
        OrderCutoffError,
        OrderConflictError,
        OrderForbiddenError,
        OrderNotFoundError,
        OrderValidationError,
    ) as e:
        return _order_domain_error(e)


@request_api_bp.route("/<int:request_id>", methods=["DELETE"])
@api_permission_required("order_destroy")
def delete_request(request_id):
    """DELETE /api/requests/{request_id} — eliminar un pedido Confirmado."""
    sector_id, error = _jefe_sector_id()
    if error is not None:
        return error
    try:
        OrderService.delete_order(request_id, sector_id)
        return "", 204
    except (
        OrderCutoffError,
        OrderConflictError,
        OrderForbiddenError,
        OrderNotFoundError,
    ) as e:
        return _order_domain_error(e)
