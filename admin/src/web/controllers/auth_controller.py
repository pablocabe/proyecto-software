"""Login y logout de la aplicación privada (manual, sin Flask-Login)."""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from pydantic import ValidationError

from core.services.auth_service import AuthError, AuthService
from core.services.user_service import UserService
from core.validators.auth_validators import LoginDTO

from ..helpers.auth import (
    clear_session,
    current_user_id,
    establish_session,
    login_required,
    refresh_session_if_stale,
    safe_next,
)
from ..helpers.form_errors import mensajes_en_espanol

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

_AUTH_MESSAGES = {
    "invalid_credentials": "Email o contraseña incorrectos.",
    "user_blocked": "Tu usuario está bloqueado. Contactá a un administrador.",
}


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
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
            return render_template(
                "auth/login.html",
                form=form_data,
                errores=mensajes_en_espanol(error),
                next=next_url or "",
            )

        try:
            user = AuthService.authenticate(data.email, data.password)
        except AuthError as error:
            flash(_AUTH_MESSAGES.get(error.code, "No se pudo iniciar sesión."), "error")
            return render_template(
                "auth/login.html",
                form={"email": form_data["email"], "password": ""},
                errores={},
                next=next_url or "",
            )

        permissions = AuthService.permission_names_for(user)
        establish_session(user, permissions)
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
    clear_session()
    flash("Sesión cerrada.", "success")
    return redirect(url_for("auth.login"))
