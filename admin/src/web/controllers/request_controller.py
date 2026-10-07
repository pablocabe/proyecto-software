from flask import Blueprint, request, jsonify
from pydantic import ValidationError

from core.services.request_detail_service import RequestDetailService
from web.validators.request_validator import CreateRequestSchema


request_api_bp = Blueprint('request_api', __name__, url_prefix='/api/requests')

@request_api_bp.route('/', methods=['GET'])
def list_requests():
    """
    GET /api/requests - Listar pedidos del sector.
    """
    return jsonify({"data": [], "message": "Listado de pedidos"}), 200

@request_api_bp.route('/', methods=['POST'])
def create_request():
    """
    POST /api/requests - Crear una nueva solicitud (vianda) para un pedido.
    """
    data = request.get_json()
    
    if not data:
        return jsonify({"error": "No se enviaron datos JSON válidos."}), 400

    try:
        valid_data = CreateRequestSchema(**data)
    except ValidationError as e:
        return jsonify({
            "error": "Datos inválidos o incompletos", 
            "details": e.errors()
        }), 400

    try:
        RequestDetailService.create_request(
            order_id=valid_data.order_id,
            personnel_id=valid_data.personnel_id,
            meal_date=valid_data.meal_date,
            meal_type_id=valid_data.meal_type_id,
            menu_type_id=valid_data.menu_type_id
        )
        return jsonify({"message": "Solicitud agregada con éxito al pedido."}), 201
        
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

@request_api_bp.route('/<int:request_id>', methods=['GET'])
def get_request(request_id):
    """
    GET /api/requests/{request_id} - Obtener el detalle de un pedido.
    """
    return jsonify({"id": request_id, "data": "Detalle del pedido..."}), 200
