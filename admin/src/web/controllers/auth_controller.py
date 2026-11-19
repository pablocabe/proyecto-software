"""Login y logout de la aplicación privada (manual, sin Flask-Login)."""

import logging

from flask import Blueprint, flash, redirect, render_template, request, url_for
from pydantic import ValidationError

from core.services.auth_service import AuthError, AuthService
from core.services.user_service import UserService
from core.validators.auth_validators import LoginDTO

from ..helpers.auth import (
    clear_session,
    current_user_id,
    establish_session,
    is_private_app_user,
    login_required,
    refresh_session_if_stale,
    safe_next,
)
from ..helpers.form_errors import mensajes_en_espanol
from ..logging_config import safe_email

logger = logging.getLogger(__name__)

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

_AUTH_MESSAGES = {
    "invalid_credentials": "Email o contraseña incorrectos.",
    "user_blocked": "Tu usuario está bloqueado. Contactá a un administrador.",
    "role_not_allowed": (
        "Esta aplicación es solo para Administradores. "
        "Si sos Jefe de Servicio, Servicio de Alimentación o Sector Comedor, "
        "ingresá por el portal."
    ),
}


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Muestra el formulario de login (GET) y autentica al usuario (POST)."""
    if refresh_session_if_stale():
        return redirect(url_for("home"))

    next_url = safe_next(request.args.get("next") or request.form.get("next"))

    if request.method == "POST":
        form_data = {
            "email": request.form.get("email", ""),
            "password": request.form.get("password", ""),
        }
        try:
            data = LoginDTO(**form_data)
        except ValidationError as error:
            errores = mensajes_en_espanol(error)
            logger.warning(
                "Login rechazado: validación email=%s campos=%s",
                safe_email(form_data.get("email")),
                ",".join(errores) or "-",
            )
            return render_template(
                "auth/login.html",
                form=form_data,
                errores=errores,
                next=next_url or "",
            )

        try:
            user = AuthService.authenticate(data.email, data.password)
        except AuthError as error:
            logger.warning(
                "Login rechazado: %s email=%s",
                error.code,
                safe_email(data.email),
            )
            flash(_AUTH_MESSAGES.get(error.code, "No se pudo iniciar sesión."), "error")
            return render_template(
                "auth/login.html",
                form={"email": form_data["email"], "password": ""},
                errores={},
                next=next_url or "",
            )

        # Espejo del portal: allá no entra Administrador; acá solo Administrador.
        if not is_private_app_user(user):
            logger.warning(
                "Login rechazado: role_not_allowed email=%s",
                safe_email(data.email),
            )
            flash(_AUTH_MESSAGES["role_not_allowed"], "error")
            return render_template(
                "auth/login.html",
                form={"email": form_data["email"], "password": ""},
                errores={},
                next=next_url or "",
            )

        permissions = AuthService.permission_names_for(user)
        establish_session(user, permissions)
        logger.info("Login correcto user_id=%s email=%s", user.id, safe_email(user.email))
        flash("Sesión iniciada.", "success")
        return redirect(next_url or url_for("home"))

    return render_template(
        "auth/login.html",
        form={},
        errores={},
        next=next_url or "",
    )


@auth_bp.route("/profile")
@login_required
def profile():
    """Muestra los datos de la cuenta autenticada, sin la contraseña."""
    user_id = current_user_id()
    if user_id is None:
        return redirect(url_for("auth.login"))
    user = UserService.get(user_id)
    role_name = user.role.name if user.role else "—"
    sector_name = user.sector.name if user.sector else "Sin sector"
    return render_template(
        "auth/profile.html",
        user=user,
        role_name=role_name,
        sector_name=sector_name,
    )


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Cierra la sesión y redirige al login."""
    user_id = current_user_id()
    clear_session()
    logger.info("Logout user_id=%s", user_id if user_id is not None else "anonimo")
    flash("Sesión cerrada.", "success")
    return redirect(url_for("auth.login"))
