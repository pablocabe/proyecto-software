"""Autenticación Bearer (JWT) para la API. Independiente de la sesión Jinja."""

from datetime import datetime, timezone
from functools import wraps
from typing import Any, Callable

import jwt
from flask import current_app, g, jsonify, request

from core.models.user import User
from core.services.auth_service import AuthService
from core.services.role_service import RoleService


class ApiAuthError(Exception):
    """Token ausente, inválido o expirado."""

    def __init__(
        self, code: str = "unauthorized", message: str = "Token inválido o ausente."
    ) -> None:
        """Guarda code y message para armar la respuesta 401."""
        self.code = code
        self.message = message
        super().__init__(message)


def _jwt_secret() -> str:
    """Secreto JWT de la app (JWT_SECRET_KEY)."""
    return current_app.config["JWT_SECRET_KEY"]


def _jwt_algorithm() -> str:
    """Algoritmo JWT configurado (default HS256)."""
    return current_app.config.get("JWT_ALGORITHM", "HS256")


def _token_ttl():
    """TTL del access token (JWT_ACCESS_TOKEN_EXPIRES)."""
    return current_app.config["JWT_ACCESS_TOKEN_EXPIRES"]


def create_access_token(user: User) -> str:
    """Emite un JWT para esta API.

    iss dice quién lo emitió y aud para quién es. ver es la versión de
    credencial del usuario: logout y cambio de clave la dejan atrás.
    El email no viaja: el payload se puede leer y no hace falta para entrar.
    """
    now = datetime.now(timezone.utc)
    payload = {
        "iss": current_app.config["JWT_ISSUER"],
        "aud": current_app.config["JWT_AUDIENCE"],
        "sub": str(user.id),
        "ver": int(user.token_version or 0),
        "iat": now,
        "exp": now + _token_ttl(),
    }
    return jwt.encode(payload, _jwt_secret(), algorithm=_jwt_algorithm())


def decode_access_token(token: str) -> dict[str, Any]:
    """Valida firma, algoritmo, emisor, audiencia y expiración.

    Lanza ApiAuthError si falla. Un token de otra API, aunque esté firmado
    con la misma clave, no pasa: aud no es la nuestra.
    """
    try:
        return jwt.decode(
            token,
            _jwt_secret(),
            algorithms=[_jwt_algorithm()],
            issuer=current_app.config["JWT_ISSUER"],
            audience=current_app.config["JWT_AUDIENCE"],
            options={"require": ["exp", "sub", "iss", "aud", "ver"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise ApiAuthError("token_expired", "El token expiró.") from exc
    except jwt.InvalidTokenError as exc:
        raise ApiAuthError("token_invalid", "El token es inválido.") from exc


def extract_bearer_token() -> str:
    """Lee Authorization: Bearer <token>."""
    header = request.headers.get("Authorization", "")
    if not header:
        raise ApiAuthError("token_missing", "Falta el header Authorization.")
    parts = header.split(None, 1)
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1].strip():
        raise ApiAuthError(
            "token_invalid",
            "El header Authorization debe ser: Bearer <token>.",
        )
    return parts[1].strip()


def user_public_dict(user: User) -> dict[str, Any]:
    """Representación JSON del usuario autenticado (sin password)."""
    role = RoleService.get(user.role_id)
    sector = None
    if user.sector_id and user.sector is not None:
        sector = {"id": user.sector.id, "name": user.sector.name}
    elif user.sector_id is not None:
        sector = {"id": user.sector_id, "name": None}

    return {
        "id": user.id,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "role": role.name if role else None,
        "sector": sector,
    }


def get_current_api_user() -> User:
    """Usuario activo asociado al Bearer token de la request actual."""
    token = extract_bearer_token()
    payload = decode_access_token(token)
    try:
        user_id = int(payload["sub"])
        token_version = int(payload["ver"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ApiAuthError("token_invalid", "El token es inválido.") from exc

    user = AuthService.get_active_user(user_id)
    if user is None:
        raise ApiAuthError("unauthorized", "Usuario inexistente o bloqueado.")
    if token_version != int(user.token_version or 0):
        raise ApiAuthError(
            "token_revoked",
            "El token fue revocado. Volvé a iniciar sesión.",
        )
    return user


def api_auth_required(view: Callable):
    """Exige Bearer válido. Deja el usuario en g.api_user. Responde 401 en JSON."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        """Resuelve Bearer a g.api_user o responde 401 JSON."""
        try:
            g.api_user = get_current_api_user()
        except ApiAuthError as error:
            return (
                jsonify(
                    {
                        "error": {
                            "code": error.code,
                            "message": error.message,
                        }
                    }
                ),
                401,
            )
        return view(*args, **kwargs)

    return wrapped


def role_name_of(user: User) -> str | None:
    """Nombre del rol del usuario, para acotar un recurso (el sector del jefe).

    No decide si la operación está permitida: eso lo pregunta
    ``api_permission_required`` contra el catálogo.
    """
    role = RoleService.get(user.role_id)
    return role.name if role else None


def api_permission_required(permission: str):
    """Exige Bearer y un permiso del catálogo (403 si no está).

    El nombre es el mismo que usa la web (``personnel_index``, ``order_new``).
    Quién lo tiene sale de la tabla de permisos del rol, releída en cada
    request. No se escribe una lista de roles en el controlador.
    """

    def decorator(view: Callable):
        """Envuelve la vista con api_auth_required + chequeo del permiso."""

        @wraps(view)
        @api_auth_required
        def wrapped(*args, **kwargs):
            """Responde 403 JSON si el permiso no está en el catálogo del usuario."""
            names = AuthService.permission_names_for(g.api_user)
            if permission not in names:
                return (
                    jsonify(
                        {
                            "error": {
                                "code": "forbidden",
                                "message": "No tenés permisos para esta operación.",
                            }
                        }
                    ),
                    403,
                )
            return view(*args, **kwargs)

        return wrapped

    return decorator
