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

from core.services.system_setting_service import SystemSettingService

users_bp = Blueprint("users", __name__, url_prefix="/users")

def _form_context(form=None, errores=None):
    """Form, errores y catálogos (vía servicios, no repos)."""
    roles = RoleService.list_all()
    jefe_role_id = next(
        (role.id for role in roles if role.name == ROLE_JEFE_DE_SERVICIO),
        None,
    )
    return {
        "form": form or {},
        "errores": errores or {},
        "roles": roles,
        "sectors": SectorService.list_active(),
        "jefe_role_id": jefe_role_id,
    }


def _user_to_form(user) -> dict:
    return {
        "first_name": user.first_name,
        "last_name": user.last_name,
        "email": user.email,
        "dni": user.dni,
        "role_id": str(user.role_id),
        "sector_id": str(user.sector_id) if user.sector_id else "",
        "is_active": "1" if user.is_active else "0",
        "password": "",
        "confirm_password": "",
    }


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


@users_bp.route("/<int:user_id>")
@permission_required("user_show")
def show(user_id: int):
    try:
        user = UserService.get(user_id)
    except UserNotFoundError:
        abort(404)
    return render_template(
        "users/show.html",
        user=user,
        protected=UserService.is_protected_admin(user),
    )


@users_bp.route("/new", methods=["GET", "POST"])
@permission_required("user_new")
def new():
    if request.method == "POST":
        form_data = request.form.to_dict()
        try:
            data = UserCreateDTO(**form_data)
        except ValidationError as error:
            return render_template(
                "users/new.html",
                **_form_context(form=form_data, errores=mensajes_en_espanol(error)),
            )

        try:
            user = UserService.create(data)
        except UserValidationError as error:
            return render_template(
                "users/new.html",
                **_form_context(
                    form=form_data,
                    errores=codigos_en_espanol(error.errors),
                ),
            )

        flash("Usuario creado con éxito.", "success")
        return redirect(url_for("users.show", user_id=user.id))

    return render_template("users/new.html", **_form_context())


@users_bp.route("/<int:user_id>/edit", methods=["GET", "POST"])
@permission_required("user_update")
def edit(user_id: int):
    try:
        user = UserService.get(user_id)
    except UserNotFoundError:
        abort(404)

    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json

    if request.method == "POST":
        form_data = request.form.to_dict()
        # El estado solo se cambia con Activar/Desactivar, no desde el formulario.
        form_data["is_active"] = "1" if user.is_active else "0"
        try:
            data = UserUpdateDTO(**form_data)
        except ValidationError as error:
            errores = mensajes_en_espanol(error)
            if is_ajax:
                return jsonify({"success": False, "errors": errores}), 422
            return render_template(
                "users/edit.html",
                user=user,
                **_form_context(form=form_data, errores=errores),
            )

        try:
            user = UserService.update(user_id, data)
        except UserNotFoundError:
            abort(404)
        except UserValidationError as error:
            errores = codigos_en_espanol(error.errors)
            if is_ajax:
                return jsonify({"success": False, "errors": errores}), 422
            return render_template(
                "users/edit.html",
                user=user,
                **_form_context(
                    form=form_data,
                    errores=errores,
                ),
            )

        flash("Usuario actualizado con éxito.", "success")
        if is_ajax:
            return jsonify({"success": True, "redirect": url_for("users.index")})
        return redirect(url_for("users.index"))

    return render_template(
        "users/edit.html",
        user=user,
        **_form_context(form=_user_to_form(user)),
    )


@users_bp.route("/<int:user_id>/delete", methods=["POST"])
@users_bp.route("/<int:user_id>/toggle-active", methods=["POST"])
@permission_required("user_destroy")
def delete(user_id: int):
    """Cambia el estado del usuario (Activar / Desactivar)."""
    try:
        new_state = UserService.toggle_active(user_id)
    except UserNotFoundError:
        abort(404)
    except UserValidationError as error:
        errores = codigos_en_espanol(error.errors)
        flash(errores.get("form", "No se pudo cambiar el estado del usuario."), "error")
        return redirect(request.referrer or url_for("users.show", user_id=user_id))

    if new_state:
        flash("Usuario activado con éxito.", "success")
    else:
        flash("Usuario desactivado con éxito.", "warning")

    return redirect(request.referrer or url_for("users.index"))
