"""API de autenticación (enunciado §9 y Ampliaciones Etapa 2).

POST /api/auth/login
POST /api/auth/google
POST /api/auth/logout
GET  /api/auth/me

Reutiliza AuthService / LoginDTO / GoogleLoginDTO. Emite JWT (no sesión Flask).
"""

import logging

from flask import Blueprint, current_app, g, jsonify, request
from pydantic import ValidationError

from core.constants.roles import (
    ROLE_ADMINISTRADOR,
    ROLE_JEFE_DE_SERVICIO,
    ROLE_SECTOR_COMEDOR,
    ROLE_SERVICIO_ALIMENTACION,
)
from core.services.auth_service import AuthError, AuthService
from core.services.user_service import UserService
from core.validators.auth_validators import GoogleLoginDTO, LoginDTO
from web.helpers.jwt_auth import (
    api_auth_required,
    create_access_token,
    role_name_of,
    user_public_dict,
)
from web.logging_config import safe_email

logger = logging.getLogger(__name__)

auth_api_bp = Blueprint("api_auth", __name__, url_prefix="/api/auth")

_AUTH_MESSAGES = {
    "invalid_credentials": "Email o contraseña incorrectos.",
    "invalid_google_token": "El token de Google es inválido o expiró.",
    "user_not_registered": (
        "No existe una cuenta registrada con ese email. "
        "Solicitá el alta a un administrador."
    ),
    "user_blocked": "Tu usuario está bloqueado. Contactá a un administrador.",
}

# El portal solo lo usan estos tres roles. El Administrador sigue en Flask.
_PORTAL_ROLES = frozenset(
    {
        ROLE_JEFE_DE_SERVICIO,
        ROLE_SERVICIO_ALIMENTACION,
        ROLE_SECTOR_COMEDOR,
    }
)


def _validation_error_payload(error: ValidationError) -> dict:
    """Arma el sobre JSON de validation_error a partir de Pydantic."""
    fields: dict[str, list[str]] = {}
    for item in error.errors(include_context=False, include_input=False):
        campo = str(item["loc"][0]) if item["loc"] else "body"
        fields.setdefault(campo, []).append(item.get("type") or item.get("msg", "Campo inválido"))
    return {
        "error": {
            "code": "validation_error",
            "message": "Datos de entrada inválidos.",
            "fields": fields,
        }
    }


@auth_api_bp.post("/login")
def login():
    """Inicia sesión operativa y devuelve un access_token Bearer.

    No emite token para el rol Administrador: ese usuario entra por Flask.
    """
    body = request.get_json(silent=True)
    if body is None:
        logger.warning("Login API rechazado: cuerpo no es JSON")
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
    if not isinstance(body, dict):
        logger.warning("Login API rechazado: el cuerpo JSON no es un objeto")
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Datos de entrada inválidos.",
                    }
                }
            ),
            422,
        )

    try:
        data = LoginDTO(**body)
    except ValidationError as error:
        email = body.get("email") if isinstance(body, dict) else None
        logger.warning(
            "Login API rechazado: validación email=%s",
            safe_email(email),
        )
        return jsonify(_validation_error_payload(error)), 422

    try:
        user = AuthService.authenticate(data.email, data.password)
    except AuthError as error:
        logger.warning(
            "Login API rechazado: %s email=%s",
            error.code,
            safe_email(data.email),
        )
        return (
            jsonify(
                {
                    "error": {
                        "code": error.code,
                        "message": _AUTH_MESSAGES.get(error.code, "No se pudo iniciar sesión."),
                    }
                }
            ),
            401,
        )

    # No va en AuthService.authenticate: ese método también lo usa el login
    # de Flask, y el Administrador tiene que seguir entrando a la aplicación privada.
    role_name = role_name_of(user)
    if role_name not in _PORTAL_ROLES:
        logger.warning(
            "Login API rechazado: rol no habilitado email=%s",
            safe_email(data.email),
        )
        if role_name == ROLE_ADMINISTRADOR:
            message = "El rol Administrador ingresa por la aplicación privada, " "no por el portal."
        else:
            message = "Tu rol no puede ingresar al portal."
        return (
            jsonify(
                {
                    "error": {
                        "code": "forbidden",
                        "message": message,
                    }
                }
            ),
            403,
        )

    token = create_access_token(user)
    logger.info(
        "Login API correcto user_id=%s email=%s",
        user.id,
        safe_email(user.email),
    )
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


@auth_api_bp.post("/google")
def login_google():
    """Inicia sesión con un ID token de Google Identity Services y emite un JWT Bearer."""
    body = request.get_json(silent=True)
    if body is None:
        logger.warning("Login Google API rechazado: cuerpo no es JSON")
        return (
            jsonify(
                {
                    "error": {
                        "code": "invalid_json",
                        "message": "Se esperaba un cuerpo JSON con el id_token de Google.",
                    }
                }
            ),
            400,
        )
    if not isinstance(body, dict):
        logger.warning("Login Google API rechazado: el cuerpo JSON no es un objeto")
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Datos de entrada inválidos.",
                    }
                }
            ),
            422,
        )

    try:
        data = GoogleLoginDTO(**body)
    except ValidationError as error:
        logger.warning("Login Google API rechazado: validación id_token")
        return jsonify(_validation_error_payload(error)), 422

    client_id = str(current_app.config.get("GOOGLE_CLIENT_ID") or "")
    try:
        user = AuthService.authenticate_google(data.id_token, client_id)
    except AuthError as error:
        logger.warning("Login Google API rechazado: %s", error.code)
        status_code = 401 if error.code == "invalid_google_token" else 403
        return (
            jsonify(
                {
                    "error": {
                        "code": error.code,
                        "message": _AUTH_MESSAGES.get(
                            error.code, "No se pudo iniciar sesión con Google."
                        ),
                    }
                }
            ),
            status_code,
        )

    role_name = role_name_of(user)
    if role_name not in _PORTAL_ROLES:
        logger.warning(
            "Login Google API rechazado: rol no habilitado email=%s",
            safe_email(user.email),
        )
        if role_name == ROLE_ADMINISTRADOR:
            message = (
                "El rol Administrador ingresa por la aplicación privada, "
                "no por el portal."
            )
        else:
            message = "Tu rol no puede ingresar al portal."
        return (
            jsonify(
                {
                    "error": {
                        "code": "forbidden",
                        "message": message,
                    }
                }
            ),
            403,
        )

    token = create_access_token(user)
    logger.info(
        "Login Google API correcto user_id=%s email=%s",
        user.id,
        safe_email(user.email),
    )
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
    """Cierra la credencial de la API.

    Sube la versión guardada en el usuario. Este Bearer, y cualquier otro
    emitido antes, deja de aceptarse aunque falten horas para exp.
    """
    UserService.revoke_access_tokens(g.api_user)
    logger.info("Logout API user_id=%s", g.api_user.id)
    return jsonify({"message": "Sesión cerrada."}), 200


@auth_api_bp.get("/me")
@api_auth_required
def me():
    """Datos del usuario autenticado por el token Bearer."""
    return jsonify(user_public_dict(g.api_user)), 200
