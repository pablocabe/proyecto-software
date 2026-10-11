from datetime import datetime, date
from flask import Blueprint, request, jsonify, session
from pydantic import ValidationError

from core.database import db
from core.models.order import Order
from core.models.request_detail import RequestDetail
from core.services.order_service import OrderService, OrderValidationError
from core.validators.order_validator import OrderCreateDTO
from core.services.user_service import UserService
from core.services.role_service import RoleService
from core.services.request_detail_service import RequestDetailService
from core.repositories.order_repository import OrderRepository
from core.constants.roles import ROLE_JEFE_DE_SERVICIO
from web.helpers.auth import current_user_id

request_api_bp = Blueprint('request_api', __name__, url_prefix='/api/requests')


@request_api_bp.route('', methods=['GET'])
@request_api_bp.route('/', methods=['GET'])
def list_requests():
    """
    GET /api/requests — listar pedidos
    """
    user_id = current_user_id()
    sector_id = None
    if user_id:
        user = UserService.find_by_id(user_id)
        if user:
            role = RoleService.get(user.role_id)
            if role and role.name == ROLE_JEFE_DE_SERVICIO:
                sector_id = user.sector_id

    orders = OrderService.list_orders(sector_id=sector_id)
    
    # Filtros opcionales
    status_filter = request.args.get("status")
    start_date_str = request.args.get("start_date")
    end_date_str = request.args.get("end_date")

    data = []
    for o in orders:
        status = OrderService.get_order_status(o)
        if status_filter and status.lower() != status_filter.lower():
            continue
            
        requests_list = o.requests
        if start_date_str:
            s_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
            requests_list = [r for r in requests_list if r.meal_date >= s_date]
        if end_date_str:
            e_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
            requests_list = [r for r in requests_list if r.meal_date <= e_date]

        meals_count = {}
        menus_count = {}
        for r in requests_list:
            m_type = r.meal_type.type if r.meal_type else str(r.meal_type_id)
            meals_count[m_type] = meals_count.get(m_type, 0) + 1
            menu_name = r.menu_type.name if r.menu_type else str(r.menu_type_id)
            menus_count[menu_name] = menus_count.get(menu_name, 0) + 1

        data.append({
            "id": o.id,
            "sector_id": o.sector_id,
            "sector_name": o.sector.name if o.sector else None,
            "load_date": o.load_date.isoformat(),
            "status": status,
            "total_requests": len(requests_list),
            "totals_by_meal": meals_count,
            "totals_by_menu": menus_count
        })

    return jsonify({"data": data}), 200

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
        start_date = datetime.strptime(body["start_date"], "%Y-%m-%d").date()
        end_date = datetime.strptime(body["end_date"], "%Y-%m-%d").date()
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
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        return jsonify({"error": f"Error interno: {str(e)}"}), 500

@request_api_bp.route('/<int:request_id>', methods=['GET'])
def get_request(request_id):
    """
    GET /api/requests/{request_id} — obtener un pedido
    """
    order = OrderService.get_by_id(request_id)
    if not order:
        return jsonify({"error": "Pedido no encontrado."}), 404

    user_id = current_user_id()
    if user_id:
        user = UserService.find_by_id(user_id)
        if user and user.sector_id and order.sector_id != user.sector_id:
            role = RoleService.get(user.role_id)
            if role and role.name == ROLE_JEFE_DE_SERVICIO:
                return jsonify({"error": "No tiene permisos para ver pedidos de otro sector."}), 403

    meals_count = {}
    menus_count = {}
    details = []
    for r in order.requests:
        m_type = r.meal_type.type if r.meal_type else str(r.meal_type_id)
        meals_count[m_type] = meals_count.get(m_type, 0) + 1
        menu_name = r.menu_type.name if r.menu_type else str(r.menu_type_id)
        menus_count[menu_name] = menus_count.get(menu_name, 0) + 1

        details.append({
            "id": r.id,
            "personnel_id": r.personnel_id,
            "personnel_name": f"{r.personnel.last_name}, {r.personnel.first_name}" if r.personnel else None,
            "meal_date": r.meal_date.isoformat(),
            "meal_type": m_type,
            "menu_type": menu_name,
            "condition": r.condition
        })

    return jsonify({
        "id": order.id,
        "sector_id": order.sector_id,
        "sector_name": order.sector.name if order.sector else None,
        "load_date": order.load_date.isoformat(),
        "status": OrderService.get_order_status(order),
        "total_requests": len(order.requests),
        "totals_by_meal": meals_count,
        "totals_by_menu": menus_count,
        "requests": details
    }), 200

@request_api_bp.route('/<int:request_id>', methods=['PUT'])
def update_request(request_id):
    """
    PUT /api/requests/{request_id} — modificar un pedido
    """
    order = OrderService.get_by_id(request_id)
    if not order:
        return jsonify({"error": "Pedido no encontrado."}), 404

    user_id = current_user_id()
    if user_id:
        user = UserService.find_by_id(user_id)
        if user and user.sector_id and order.sector_id != user.sector_id:
            return jsonify({"error": "No tiene permisos para modificar pedidos de otro sector."}), 403

    if OrderService.get_order_status(order) != "Confirmado":
        return jsonify({"error": "Solo se pueden modificar pedidos en estado 'Confirmado'."}), 409

    body = request.get_json()
    if not body:
        return jsonify({"error": "Datos JSON requeridos."}), 400

    try:
        start_date = datetime.strptime(body["start_date"], "%Y-%m-%d").date()
        end_date = datetime.strptime(body["end_date"], "%Y-%m-%d").date()
        meal_data = body.get("meal_data", {})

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
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 400

@request_api_bp.route('/<int:request_id>', methods=['DELETE'])
def delete_request(request_id):
    """
    DELETE /api/requests/{request_id} — eliminar un pedido
    """
    order = OrderService.get_by_id(request_id)
    if not order:
        return jsonify({"error": "Pedido no encontrado."}), 404

    user_id = current_user_id()
    sector_id = None
    if user_id:
        user = UserService.find_by_id(user_id)
        if user and user.sector_id:
            if order.sector_id != user.sector_id:
                return jsonify({"error": "No tiene permisos para eliminar pedidos de otro sector."}), 403
            sector_id = user.sector_id

    try:
        OrderService.delete_order(request_id, sector_id)
        return jsonify({"message": "Pedido eliminado exitosamente."}), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 409
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@request_api_bp.route('/availability', methods=['GET'])
def check_availability():
    """
    GET /api/requests/availability — consultar viandas ocupadas por rango de fechas
    """
    start_date_str = request.args.get("start_date")
    end_date_str = request.args.get("end_date")

    if not start_date_str or not end_date_str:
        return jsonify({"taken": []})

    try:
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"taken": []}), 400

    taken_records = db.session.query(
        RequestDetail.personnel_id,
        RequestDetail.meal_type_id
    ).filter(
        RequestDetail.meal_date >= start_date,
        RequestDetail.meal_date <= end_date
    ).distinct().all()

    taken = [{"personnel_id": r[0], "meal_type_id": r[1]} for r in taken_records]
    return jsonify({"taken": taken}), 200
