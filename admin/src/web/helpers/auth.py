"""Sesión de la app privada y gates de acceso (capa web)."""

from functools import wraps
from typing import Callable
from urllib.parse import urlparse

from flask import abort, flash, jsonify, redirect, request, session, url_for

from core.constants.roles import ROLE_ADMINISTRADOR
from core.services.auth_service import AuthService
from core.services.role_service import RoleService

from .http import wants_json

# Claves guardadas en la sesión server-side tras un login exitoso.
SESSION_USER_ID = "user_id"
SESSION_USER_NAME = "user_name"
SESSION_PERMISSIONS = "permissions"


def is_private_app_user(user) -> bool:
    """True si el usuario puede operar la app privada (solo Administrador)."""
    role = RoleService.get(user.role_id)
    return role is not None and role.name == ROLE_ADMINISTRADOR


def safe_next(raw: str | None) -> str | None:
    """Solo paths relativos locales (evita open redirect)."""
    if not raw:
        return None
    parsed = urlparse(raw)
    if parsed.scheme or parsed.netloc:
        return None
    if not raw.startswith("/") or raw.startswith("//"):
        return None
    return raw


def login_url_with_next() -> str:
    """URL del login con la ruta actual como `next` (si es segura)."""
    target = request.full_path
    if target.endswith("?"):
        target = target[:-1]
    nxt = safe_next(target)
    if nxt and nxt != "/":
        return url_for("auth.login", next=nxt)
    return url_for("auth.login")


def establish_session(user, permissions: list[str]) -> None:
    """Escribe los datos de autenticación en la sesión Flask-Session."""
    session.clear()
    session.permanent = True
    session[SESSION_USER_ID] = user.id
    session[SESSION_USER_NAME] = f"{user.first_name} {user.last_name}"
    session[SESSION_PERMISSIONS] = list(permissions)


def clear_session() -> None:
    """Vacía la sesión del usuario."""
    session.clear()


def current_user_id() -> int | None:
    """ID del usuario en sesión, o None si no hay sesión."""
    return session.get(SESSION_USER_ID)


def current_permissions() -> list[str]:
    """Lista de permisos guardados en la sesión."""
    perms = session.get(SESSION_PERMISSIONS) or []
    return list(perms)


def has_permission(permission: str) -> bool:
    """Indica si el usuario en sesión tiene el permiso dado."""
    return permission in current_permissions()


def refresh_session_if_stale() -> bool:
    """Si el usuario de sesión fue bloqueado, borrado o no es Administrador, limpia.

    También sincroniza nombre y permisos desde la BD (p. ej. tras un seed nuevo),
    para que el menú lateral refleje permisos sin forzar un re-login.
    """
    user_id = current_user_id()
    if user_id is None:
        return False
    user = AuthService.get_active_user(user_id)
    if user is None or not is_private_app_user(user):
        clear_session()
        return False
    session[SESSION_USER_NAME] = f"{user.first_name} {user.last_name}"
    session[SESSION_PERMISSIONS] = AuthService.permission_names_for(user)
    return True


def _json_gate_error(message: str, status: int, *, redirect_to: str | None = None):
    """Error de sesión o permiso para un modal. El front lee ``errors.form``."""
    payload: dict = {"success": False, "errors": {"form": message}}
    if redirect_to:
        payload["redirect"] = redirect_to
    return jsonify(payload), status


def login_required(view: Callable):
    """Exige sesión activa.

    Navegación HTML: redirige al login. Pedido con ``Accept: application/json``
    (modal): responde 401 JSON. Si no, ``response.json()`` del front recibe
    el HTML del login y falla.
    """

    @wraps(view)
    def wrapped(*args, **kwargs):
        """Cierra la vista si no hay sesión; JSON 401 o redirect al login."""
        if not refresh_session_if_stale():
            if wants_json():
                return _json_gate_error(
                    "Debés iniciar sesión para continuar.",
                    401,
                    redirect_to=login_url_with_next(),
                )
            flash("Debés iniciar sesión para continuar.", "warning")
            return redirect(login_url_with_next())
        return view(*args, **kwargs)

    return wrapped


def permission_required(permission: str):
    """Exige sesión + un permiso concreto (p. ej. user_index).

    Sin permiso, la navegación HTML responde 403 con la página de error.
    Un modal (``wants_json``) recibe 403 JSON con el mismo mensaje en
    ``errors.form``.
    """

    def decorator(view: Callable):
        """Envuelve la vista con login_required + chequeo del permiso."""

        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            """Cierra la vista si falta el permiso; JSON 403 o abort(403)."""
            if not has_permission(permission):
                if wants_json():
                    return _json_gate_error(
                        "No tenés permiso para realizar esta acción.",
                        403,
                    )
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator
