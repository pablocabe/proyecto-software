"""
Controlador de API para /api/orders.
Mantiene compatibilidad y delega a los endpoints de pedidos de /api/requests.
"""
from flask import Blueprint
from .request_controller import (
    list_requests,
    create_request,
    get_request,
    update_request,
    delete_request,
    check_availability
)

orders_api_bp = Blueprint('orders_api', __name__, url_prefix='/api/orders')

# Mapeo de rutas delegadas al controlador unificado de solicitudes/pedidos
orders_api_bp.add_url_rule('', view_func=list_requests, methods=['GET'])
orders_api_bp.add_url_rule('/', view_func=list_requests, methods=['GET'])
orders_api_bp.add_url_rule('', view_func=create_request, methods=['POST'])
orders_api_bp.add_url_rule('/', view_func=create_request, methods=['POST'])
orders_api_bp.add_url_rule('/<int:request_id>', view_func=get_request, methods=['GET'])
orders_api_bp.add_url_rule('/<int:request_id>', view_func=update_request, methods=['PUT'])
orders_api_bp.add_url_rule('/<int:request_id>', view_func=delete_request, methods=['DELETE'])
orders_api_bp.add_url_rule('/availability', view_func=check_availability, methods=['GET'])
