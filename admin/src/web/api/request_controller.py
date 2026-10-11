from datetime import date
from flask import Blueprint, request, jsonify

from core.database import db
from core.models.request_detail import RequestDetail
from core.services.order_service import OrderService, OrderValidationError
from core.validators.order_validator import OrderCreateDTO
from core.services.user_service import UserService
from core.services.role_service import RoleService
from core.services.request_detail_service import RequestDetailService
from core.repositories.order_repository import OrderRepository
from core.constants.roles import ROLE_JEFE_DE_SERVICIO
from core.utils.dates import parse_api_date, parse_optional_date
from web.helpers.auth import current_user_id

request_api_bp = Blueprint('request_api', __name__, url_prefix='/api/requests')


@request_api_bp.route('', methods=['GET'])
@request_api_bp.route('/', methods=['GET'])
def list_requests():
    """
    GET /api/requests — listar pedidos
    Entrada: filtros por query — rango de fechas, tipo de comida, tipo de menú, estado; paginación.
    Salida: listado paginado de pedidos con sus totales por comida y tipo de menú en JSON.
    """
    user_id = current_user_id()
    if not user_id:
        return jsonify({"error": "Autenticación requerida."}), 401

    user = UserService.find_by_id(user_id)
    if not user:
        return jsonify({"error": "Usuario no encontrado."}), 401

    role = RoleService.get(user.role_id)
    sector_id = None
    if role and role.name == ROLE_JEFE_DE_SERVICIO:
        sector_id = user.sector_id
        if not sector_id:
            return jsonify({"error": "El Jefe de Servicio no tiene sector asignado."}), 403

    orders = OrderService.list_orders(sector_id=sector_id)
    
    # Filtros opcionales por query
    status_filter = request.args.get("status")
    s_date = parse_optional_date(request.args.get("start_date"))
    e_date = parse_optional_date(request.args.get("end_date"))
    meal_type_id = request.args.get("meal_type_id", type=int)
    menu_type_id = request.args.get("menu_type_id", type=int)

    filtered_orders = []
    for o in orders:
        status = OrderService.get_order_status(o)
        if status_filter and status.lower() != status_filter.lower():
            continue
            
        requests_list = o.requests
        if s_date:
            requests_list = [r for r in requests_list if r.meal_date >= s_date]
        if e_date:
            requests_list = [r for r in requests_list if r.meal_date <= e_date]
        if meal_type_id:
            requests_list = [r for r in requests_list if r.meal_type_id == meal_type_id]
        if menu_type_id:
            requests_list = [r for r in requests_list if r.menu_type_id == menu_type_id]

        if (s_date or e_date or meal_type_id or menu_type_id) and not requests_list:
            continue

        # Usar la serialización delegada en OrderService
        filtered_orders.append(OrderService.serialize_order_summary(o, requests_list))

    # Paginación
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 25, type=int)
    if page < 1:
        page = 1
    if per_page < 1 or per_page > 100:
        per_page = 25

    total_count = len(filtered_orders)
    total_pages = max(1, (total_count + per_page - 1) // per_page)
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page

    return jsonify({
        "page": page,
        "per_page": per_page,
        "total": total_count,
        "total_pages": total_pages,
        "data": filtered_orders[start_idx:end_idx]
    }), 200


@request_api_bp.route('', methods=['POST'])
@request_api_bp.route('/', methods=['POST'])
def create_request():
    """
    POST /api/requests — crear un pedido
    """
    body = request.get_json()
    if not body:
        return jsonify({"error": "No se enviaron datos JSON válidos."}), 400

    user_id = current_user_id()
    if not user_id:
        return jsonify({"error": "Usuario no autenticado."}), 401

    user = UserService.find_by_id(user_id)
    if not user or not user.sector_id:
        return jsonify({"error": "El usuario no pertenece a un sector."}), 403

    try:
        start_date = parse_api_date(body["start_date"])
        end_date = parse_api_date(body["end_date"])
        meal_data = body.get("meal_data", {})

        order_dto = OrderCreateDTO(
            load_date=date.today(),
            service_chief_id=user.id,
            sector_id=user.sector_id
        )

        order = OrderService.create_full_order(
            order_dto=order_dto,
            start_date=start_date,
            end_date=end_date,
            meal_data=meal_data
        )

        return jsonify({
            "message": "Pedido creado exitosamente.",
            "id": order.id,
            "status": OrderService.get_order_status(order)
        }), 201

    except OrderValidationError as e:
        return jsonify({"error": e.errors}), 409
    except (ValueError, KeyError) as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Error interno: {str(e)}"}), 500


@request_api_bp.route('/<int:request_id>', methods=['GET'])
def get_request(request_id):
    """
    GET /api/requests/{request_id} — obtener un pedido
    Salida: detalle completo del pedido usando OrderService.serialize_order_detail.
    """
    order = OrderService.get_by_id(request_id)
    if not order:
        return jsonify({"error": "Pedido no encontrado."}), 404

    user_id = current_user_id()
    if not user_id:
        return jsonify({"error": "Autenticación requerida."}), 401

    user = UserService.find_by_id(user_id)
    if user and user.sector_id and order.sector_id != user.sector_id:
        role = RoleService.get(user.role_id)
        if role and role.name == ROLE_JEFE_DE_SERVICIO:
            return jsonify({"error": "No tiene permisos para ver pedidos de otro sector."}), 403

    return jsonify(OrderService.serialize_order_detail(order)), 200


@request_api_bp.route('/<int:request_id>', methods=['PUT'])
def update_request(request_id):
    """
    PUT /api/requests/{request_id} — modificar un pedido
    Solo para pedidos en estado 'Confirmado' de su propio sector.
    """
    order = OrderService.get_by_id(request_id)
    if not order:
        return jsonify({"error": "Pedido no encontrado."}), 404

    user_id = current_user_id()
    if not user_id:
        return jsonify({"error": "Autenticación requerida."}), 401

    user = UserService.find_by_id(user_id)
    if user and user.sector_id and order.sector_id != user.sector_id:
        return jsonify({"error": "No tiene permisos para modificar pedidos de otro sector."}), 403

    if OrderService.get_order_status(order) != "Confirmado":
        return jsonify({"error": "Solo se pueden modificar pedidos en estado 'Confirmado'."}), 409

    body = request.get_json()
    if not body:
        return jsonify({"error": "Datos JSON requeridos."}), 400

    try:
        start_date_str = body.get("start_date")
        end_date_str = body.get("end_date")
        meal_data = body.get("meal_data", {})

        if not start_date_str or not end_date_str:
            return jsonify({"error": "start_date y end_date requeridos."}), 400

        start_date = parse_api_date(start_date_str)
        end_date = parse_api_date(end_date_str)

        # Modificación atómica de viandas del pedido
        RequestDetailService.create_batch_requests(
            order_id=order.id,
            sector_id=order.sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_data=meal_data
        )
        OrderRepository.commit()

        return jsonify({
            "message": "Pedido modificado exitosamente.",
            "id": order.id,
            "status": OrderService.get_order_status(order)
        }), 200
    except ValueError as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400


@request_api_bp.route('/<int:request_id>', methods=['DELETE'])
def delete_request(request_id):
    """
    DELETE /api/requests/{request_id} — eliminar un pedido
    Solo para pedidos en estado 'Confirmado' de su propio sector.
    """
    order = OrderService.get_by_id(request_id)
    if not order:
        return jsonify({"error": "Pedido no encontrado."}), 404

    user_id = current_user_id()
    if not user_id:
        return jsonify({"error": "Autenticación requerida."}), 401

    sector_id = None
    user = UserService.find_by_id(user_id)
    if user and user.sector_id:
        if order.sector_id != user.sector_id:
            return jsonify({"error": "No tiene permisos para eliminar pedidos de otro sector."}), 403
        sector_id = user.sector_id

    try:
        OrderService.delete_order(request_id, sector_id)
        return jsonify({}), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 409
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@request_api_bp.route('/availability', methods=['GET'])
def check_availability():
    """
    GET /api/requests/availability — consultar viandas ocupadas por rango de fechas
    """
    s_date = parse_optional_date(request.args.get("start_date"))
    e_date = parse_optional_date(request.args.get("end_date"))

    if not s_date or not e_date:
        return jsonify({"taken": []}), 400 if (request.args.get("start_date") or request.args.get("end_date")) else 200

    taken_records = db.session.query(
        RequestDetail.personnel_id,
        RequestDetail.meal_type_id
    ).filter(
        RequestDetail.meal_date >= s_date,
        RequestDetail.meal_date <= e_date
    ).distinct().all()

    taken = [{"personnel_id": r[0], "meal_type_id": r[1]} for r in taken_records]
    return jsonify({"taken": taken}), 200
