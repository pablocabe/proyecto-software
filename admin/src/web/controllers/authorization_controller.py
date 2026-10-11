from datetime import date
from flask import Blueprint, request, jsonify
from pydantic import ValidationError

from core.services.authorization_service import (
    AuthorizationService,
    AuthorizationValidationError,
    AuthorizationNotFoundError,
    AuthorizationConflictError,
    AuthorizationForbiddenError,
)
from core.services.user_service import UserService
from core.services.role_service import RoleService
from core.constants.roles import (
    ROLE_ADMINISTRADOR,
    ROLE_SERVICIO_ALIMENTACION,
    ROLE_SECTOR_COMEDOR,
)
from core.validators.authorization_validator import (
    OrderAuthorizationDTO,
    OrderRejectDTO,
)
from core.utils.dates import parse_optional_date, format_api_date
from web.helpers.auth import current_user_id

authorization_api_bp = Blueprint("authorization_api", __name__, url_prefix="/api")


def _get_authenticated_user():
    """Valida la sesión del usuario actual."""
    user_id = current_user_id()
    if not user_id:
        return None, None
    user = UserService.find_by_id(user_id)
    if not user:
        return None, None
    role = RoleService.get(user.role_id)
    return user, role


def _parse_int(value: str | None) -> int | None:
    """Parsea un entero opcional, retornando None si está vacío."""
    if not value or not value.strip():
        return None
    return int(value.strip())


@authorization_api_bp.route("/authorizations", methods=["GET"])
@authorization_api_bp.route("/authorizations/", methods=["GET"])
def list_authorizations():
    """GET /api/authorizations — listar pedidos pendientes o autorizados."""
    user, role = _get_authenticated_user()
    if not user:
        return jsonify({"error": "No autenticado."}), 401

    if not role or role.name not in (ROLE_SERVICIO_ALIMENTACION, ROLE_ADMINISTRADOR):
        return jsonify({"error": "Acceso denegado: se requiere rol Servicio de Alimentación."}), 403

    try:
        start_date = parse_optional_date(request.args.get("start_date") or request.args.get("fecha_desde"))
        end_date = parse_optional_date(request.args.get("end_date") or request.args.get("fecha_hasta"))
        sector_id = _parse_int(request.args.get("sector_id") or request.args.get("sector"))
        meal_type_id = _parse_int(request.args.get("meal_type_id") or request.args.get("meal_type"))
        menu_type_id = _parse_int(request.args.get("menu_type_id") or request.args.get("menu_type"))
        page = max(1, _parse_int(request.args.get("page")) or 1)
        per_page = max(1, min(100, _parse_int(request.args.get("per_page")) or 25))
    except ValueError:
        return jsonify({"error": "Parámetros de filtro o paginación inválidos."}), 400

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
        "data": data,
        "page": page,
        "per_page": per_page,
        "total": total,
    }), 200


@authorization_api_bp.route("/authorizations/<int:request_id>", methods=["GET"])
def get_authorization_detail(request_id: int):
    """GET /api/authorizations/{request_id} — obtener el detalle de un pedido para su autorización."""
    user, role = _get_authenticated_user()
    if not user:
        return jsonify({"error": "No autenticado."}), 401

    if not role or role.name not in (ROLE_SERVICIO_ALIMENTACION, ROLE_ADMINISTRADOR):
        return jsonify({"error": "Acceso denegado: se requiere rol Servicio de Alimentación."}), 403

    try:
        detail = AuthorizationService.get_order_authorization_detail(request_id)
        return jsonify(detail), 200
    except AuthorizationNotFoundError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        return jsonify({"error": f"Error interno: {str(e)}"}), 500


@authorization_api_bp.route("/authorizations/<int:request_id>", methods=["PUT"])
def authorize_order(request_id: int):
    """PUT /api/authorizations/{request_id} — autorizar un pedido de forma nominada."""
    user, role = _get_authenticated_user()
    if not user:
        return jsonify({"error": "No autenticado."}), 401

    if not role or role.name not in (ROLE_SERVICIO_ALIMENTACION, ROLE_ADMINISTRADOR):
        return jsonify({"error": "Acceso denegado: se requiere rol Servicio de Alimentación."}), 403

    body = request.get_json()
    if not body:
        return jsonify({"error": "Cuerpo JSON requerido."}), 400

    raw_list = body if isinstance(body, list) else body.get("authorizations")
    if not raw_list or not isinstance(raw_list, list):
        return jsonify({"error": "Debe proporcionar una lista de solicitudes a autorizar."}), 400

    try:
        dto = OrderAuthorizationDTO(authorizations=raw_list)
        result = AuthorizationService.authorize_order(
            order_id=request_id,
            authorizer_id=user.id,
            items=dto.authorizations,
        )
        return jsonify(result), 200
    except ValidationError as e:
        return jsonify({"error": e.errors()}), 400
    except AuthorizationNotFoundError as e:
        return jsonify({"error": str(e)}), 404
    except AuthorizationConflictError as e:
        return jsonify({"error": str(e)}), 409
    except AuthorizationValidationError as e:
        return jsonify({"error": e.errors}), 400
    except AuthorizationForbiddenError as e:
        return jsonify({"error": str(e)}), 403
    except Exception as e:
        return jsonify({"error": f"Error interno: {str(e)}"}), 500


@authorization_api_bp.route("/authorizations/<int:request_id>/reject", methods=["POST"])
def reject_order(request_id: int):
    """POST /api/authorizations/{request_id}/reject — rechazar un pedido completo."""
    user, role = _get_authenticated_user()
    if not user:
        return jsonify({"error": "No autenticado."}), 401

    if not role or role.name not in (ROLE_SERVICIO_ALIMENTACION, ROLE_ADMINISTRADOR):
        return jsonify({"error": "Acceso denegado: se requiere rol Servicio de Alimentación."}), 403

    body = request.get_json(silent=True) or {}
    reason = body.get("reason")

    try:
        if reason:
            dto = OrderRejectDTO(reason=reason)
            reason = dto.reason

        result = AuthorizationService.reject_order(
            order_id=request_id,
            authorizer_id=user.id,
            reason=reason,
        )
        return jsonify(result), 200
    except ValidationError as e:
        return jsonify({"error": e.errors()}), 400
    except AuthorizationNotFoundError as e:
        return jsonify({"error": str(e)}), 404
    except AuthorizationConflictError as e:
        return jsonify({"error": str(e)}), 409
    except AuthorizationForbiddenError as e:
        return jsonify({"error": str(e)}), 403
    except Exception as e:
        return jsonify({"error": f"Error interno: {str(e)}"}), 500


@authorization_api_bp.route("/authorized-meals", methods=["GET"])
@authorization_api_bp.route("/authorized-meals/", methods=["GET"])
def list_authorized_meals():
    """GET /api/authorized-meals — consultar comidas autorizadas por fecha, DNI, sector o comida."""
    user, role = _get_authenticated_user()
    if not user:
        return jsonify({"error": "No autenticado."}), 401

    if not role or role.name not in (
        ROLE_SECTOR_COMEDOR,
        ROLE_SERVICIO_ALIMENTACION,
        ROLE_ADMINISTRADOR,
    ):
        return jsonify({"error": "Acceso denegado."}), 403

    fecha_str = request.args.get("fecha") or request.args.get("date")
    dni = request.args.get("dni")
    name = request.args.get("nombre") or request.args.get("name")
    sector_id_str = request.args.get("sector_id")
    meal_type_id_str = request.args.get("meal_type_id")

    if not any([fecha_str, dni, name, sector_id_str, meal_type_id_str]):
        return jsonify({
            "error": "Debe especificar al menos un parámetro de filtro (fecha, dni, nombre, sector_id o meal_type_id)."
        }), 400

    try:
        specific_date = parse_optional_date(fecha_str)
        sector_id = _parse_int(sector_id_str)
        meal_type_id = _parse_int(meal_type_id_str)
    except ValueError:
        return jsonify({"error": "Formato de filtro inválido."}), 400

    results = AuthorizationService.get_authorized_meals(
        specific_date=specific_date,
        dni=dni,
        name=name,
        sector_id=sector_id,
        meal_type_id=meal_type_id,
    )

    return jsonify({"data": results}), 200


@authorization_api_bp.route("/authorized-meals/<int:person_id>", methods=["GET"])
def get_authorized_meals_for_person(person_id: int):
    """GET /api/authorized-meals/{person_id} — consultar comidas autorizadas para una persona en una fecha."""
    user, role = _get_authenticated_user()
    if not user:
        return jsonify({"error": "No autenticado."}), 401

    if not role or role.name not in (
        ROLE_SECTOR_COMEDOR,
        ROLE_SERVICIO_ALIMENTACION,
        ROLE_ADMINISTRADOR,
    ):
        return jsonify({"error": "Acceso denegado."}), 403

    try:
        meal_date = parse_optional_date(
            request.args.get("fecha") or request.args.get("date"),
            default=date.today(),
        )
    except ValueError:
        return jsonify({"error": "Formato de fecha inválido (use YYYY-MM-DD)."}), 400

    results = AuthorizationService.get_authorized_meals_for_person(
        person_id=person_id,
        meal_date=meal_date,
    )

    return jsonify({
        "person_id": person_id,
        "date": format_api_date(meal_date),
        "authorized_meals": results,
    }), 200
