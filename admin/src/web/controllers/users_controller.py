"""CRUD web de usuarios.

Flujo: Controlador → DTO (capa 1) → UserService (capa 2) → repos vía servicios.
Español solo acá / form_errors. Gates: login + permisos user_*.
"""

from math import ceil

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from pydantic import ValidationError

from core.constants.roles import ROLE_JEFE_DE_SERVICIO
from core.services.role_service import RoleService
from core.services.sector_service import SectorService
from core.services.user_service import (
    UserNotFoundError,
    UserService,
    UserValidationError,
)
from core.validators.user_validators import UserCreateDTO, UserUpdateDTO

from ..helpers.auth import permission_required
from ..helpers.form_errors import codigos_en_espanol, mensajes_en_espanol
from ..helpers.http import wants_json

from core.services.system_setting_service import SystemSettingService

users_bp = Blueprint("users", __name__, url_prefix="/users")

def _optional_str(name: str) -> str | None:
    value = request.args.get(name, "").strip()
    return value or None


def _optional_int(name: str) -> int | None:
    raw = request.args.get(name, "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _optional_bool(name: str) -> bool | None:
    raw = request.args.get(name, "").strip().lower()
    if raw in {"1", "true", "si", "sí", "yes"}:
        return True
    if raw in {"0", "false", "no"}:
        return False
    return None


@users_bp.route("/")
@permission_required("user_index")
def index():
    """Listado con filtros, orden y paginación."""
    email = _optional_str("email")
    name = _optional_str("name")
    dni = _optional_str("dni")
    is_active = _optional_bool("is_active")
    role_id = _optional_int("role_id")
    sector_id = _optional_int("sector_id")
    sort_by = request.args.get("sort_by", "created_at").strip() or "created_at"
    sort_dir = request.args.get("sort_dir", "desc").strip() or "desc"
    page = _optional_int("page") or 1
    
    per_page = SystemSettingService.get_items_per_page()

    users, total = UserService.list(
        email=email,
        name=name,
        dni=dni,
        is_active=is_active,
        role_id=role_id,
        sector_id=sector_id,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        per_page=per_page,
    )
    total_pages = max(1, ceil(total / per_page)) if total else 1

    roles = RoleService.list_all()
    jefe_role_id = next(
        (role.id for role in roles if role.name == ROLE_JEFE_DE_SERVICIO),
        None,
    )

    return render_template(
        "users/index.html",
        users=users,
        total=total,
        page=page,
        total_pages=total_pages,
        per_page=per_page,
        roles=roles,
        sectors=SectorService.list_active(),
        jefe_role_id=jefe_role_id,
        filters={
            "email": email or "",
            "name": name or "",
            "dni": dni or "",
            "is_active": request.args.get("is_active", ""),
            "role_id": request.args.get("role_id", ""),
            "sector_id": request.args.get("sector_id", ""),
            "sort_by": sort_by,
            "sort_dir": sort_dir,
        },
    )


@users_bp.route("/new", methods=["POST"])
@permission_required("user_new")
def new():
    """Alta desde el modal del listado. No hay pantalla /new."""
    quiere_json = wants_json()
    form_data = request.form.to_dict()
    try:
        data = UserCreateDTO(**form_data)
    except ValidationError as error:
        errores = mensajes_en_espanol(error)
        if quiere_json:
            return jsonify({"success": False, "errors": errores}), 422
        for mensaje in errores.values():
            flash(mensaje, "error")
        return redirect(url_for("users.index"))

    try:
        UserService.create(data)
    except UserValidationError as error:
        errores = codigos_en_espanol(error.errors)
        if quiere_json:
            return jsonify({"success": False, "errors": errores}), 422
        for mensaje in errores.values():
            flash(mensaje, "error")
        return redirect(url_for("users.index"))

    flash("Usuario creado con éxito.", "success")
    if quiere_json:
        return jsonify({"success": True, "redirect": url_for("users.index")})
    return redirect(url_for("users.index"))


@users_bp.route("/<int:user_id>/edit", methods=["POST"])
@permission_required("user_update")
def edit(user_id: int):
    """Edición desde el modal. No hay pantalla /edit."""
    try:
        user = UserService.get(user_id)
    except UserNotFoundError:
        abort(404)

    quiere_json = wants_json()
    form_data = request.form.to_dict()
    # El estado solo se cambia con Activar/Desactivar, no desde el formulario.
    form_data["is_active"] = "1" if user.is_active else "0"
    try:
        data = UserUpdateDTO(**form_data)
    except ValidationError as error:
        errores = mensajes_en_espanol(error)
        if quiere_json:
            return jsonify({"success": False, "errors": errores}), 422
        for mensaje in errores.values():
            flash(mensaje, "error")
        return redirect(url_for("users.index"))

    try:
        UserService.update(user_id, data)
    except UserNotFoundError:
        abort(404)
    except UserValidationError as error:
        errores = codigos_en_espanol(error.errors)
        if quiere_json:
            return jsonify({"success": False, "errors": errores}), 422
        for mensaje in errores.values():
            flash(mensaje, "error")
        return redirect(url_for("users.index"))

    flash("Usuario actualizado con éxito.", "success")
    if quiere_json:
        return jsonify({"success": True, "redirect": url_for("users.index")})
    return redirect(url_for("users.index"))


@users_bp.route("/<int:user_id>/delete", methods=["POST"])
@users_bp.route("/<int:user_id>/toggle-active", methods=["POST"])
@permission_required("user_destroy")
def delete(user_id: int):
    """Baja de usuario o reactivación. Si tiene historial se desactiva, si no se borra físicamente."""
    try:
        user = UserService.get(user_id)
    except UserNotFoundError:
        abort(404)

    if not user.is_active:
        # Si estaba inactivo, la acción es Activar
        try:
            UserService.toggle_active(user_id)
            flash("Usuario activado con éxito.", "success")
        except UserValidationError as error:
            errores = codigos_en_espanol(error.errors)
            flash(errores.get("form", "No se pudo activar el usuario."), "error")
    else:
        # Si estaba activo, la acción es dar de baja (destroy)
        try:
            action = UserService.destroy(user_id)
            if action == "deleted":
                flash("Usuario eliminado del sistema con éxito.", "success")
            else:
                flash("El usuario tiene operaciones asociadas en el historial; fue desactivado.", "warning")
        except UserValidationError as error:
            errores = codigos_en_espanol(error.errors)
            flash(errores.get("form", "No se puede eliminar un administrador."), "error")

    return redirect(request.referrer or url_for("users.index"))
