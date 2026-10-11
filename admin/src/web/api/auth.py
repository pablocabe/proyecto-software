"""API de autenticación (enunciado §9).

POST /api/auth/login
POST /api/auth/logout
GET  /api/auth/me

Reutiliza AuthService / LoginDTO. Emite JWT (no sesión Flask).
"""

from flask import Blueprint, jsonify, request
from pydantic import ValidationError

from core.services.auth_service import AuthError, AuthService
from core.validators.auth_validators import LoginDTO
from web.helpers.jwt_auth import (
    api_auth_required,
    create_access_token,
    user_public_dict,
)

auth_api_bp = Blueprint("api_auth", __name__, url_prefix="/api/auth")

_AUTH_MESSAGES = {
    "invalid_credentials": "Email o contraseña incorrectos.",
    "user_blocked": "Tu usuario está bloqueado. Contactá a un administrador.",
}


def _validation_error_payload(error: ValidationError) -> dict:
    fields: dict[str, list[str]] = {}
    for item in error.errors():
        campo = str(item["loc"][0]) if item["loc"] else "body"
        fields.setdefault(campo, []).append(item.get("msg", "Campo inválido"))
    return {
        "error": {
            "code": "validation_error",
            "message": "Datos de entrada inválidos.",
            "fields": fields,
        }
    }


@auth_api_bp.post("/login")
def login():
    """Inicia sesión operativa y devuelve un access_token Bearer."""
    body = request.get_json(silent=True)
    if body is None:
        return (
            jsonify(
                {
                    "error": {
                        "code": "invalid_json",
                        "message": "Se esperaba un cuerpo JSON con email y password.",
                    }
                }
            ),
            400,
        )

    try:
        data = LoginDTO(**body)
    except ValidationError as error:
        return jsonify(_validation_error_payload(error)), 400

    try:
        user = AuthService.authenticate(data.email, data.password)
    except AuthError as error:
        return (
            jsonify(
                {
                    "error": {
                        "code": error.code,
                        "message": _AUTH_MESSAGES.get(
                            error.code, "No se pudo iniciar sesión."
                        ),
                    }
                }
            ),
            401,
        )

    token = create_access_token(user)
    return (
        jsonify(
            {
                "access_token": token,
                "token_type": "Bearer",
                "user": user_public_dict(user),
            }
        ),
        200,
    )


@auth_api_bp.post("/logout")
@api_auth_required
def logout():
    """Cierra sesión del cliente.

    Con JWT stateless el servidor no guarda el token: el cliente debe
    descartarlo. Se exige Bearer válido para alinear con el enunciado.
    """
    return jsonify({"message": "Sesión cerrada."}), 200


@auth_api_bp.get("/me")
@api_auth_required
def me():
    """Datos del usuario autenticado por el token Bearer."""
    from flask import g

    return jsonify(user_public_dict(g.api_user)), 200
