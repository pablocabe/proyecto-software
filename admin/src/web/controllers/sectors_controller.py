"""CRUD web de sectores.

Flujo: Controlador → DTO (capa 1) → SectorService (capa 2) → repos vía servicios.
Español solo acá / form_errors. Gates: login + permisos user_*.
"""

from datetime import datetime
from math import ceil

from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, session, url_for
from pydantic import ValidationError

from core.constants.roles import ROLE_JEFE_DE_SERVICIO
from core.services.role_service import RoleService
from core.services.sector_service import SectorService, SectorValidationError, SectorNotFoundError
from core.services.request_detail_service import RequestDetailService
from core.services.system_setting_service import SystemSettingService
from core.services.user_service import (
    UserService,
)
from core.validators.sector_validator import SectorFormDTO

from ..helpers.auth import permission_required
from ..helpers.form_errors import codigos_en_espanol, mensajes_en_espanol

sectors_bp = Blueprint("sectors", __name__, url_prefix="/sectors")


def _optional_str(value: str | None) -> str | None:
    return value.strip() if value and value.strip() else None

def _optional_int(value: str | None) -> int | None:
    return int(value) if value and value.strip().isdigit() else None

def _optional_bool(value: str | None) -> bool | None:
    if value is None:
        return None
    return str(value).strip() in ("1", "true", "True")

def _form_context(form=None, errores=None, *, sector_id=None):
    return {
        "form": form or {},
        "errores": errores or {},
        "jefes": UserService.list_jefes_for_sector_form(sector_id=sector_id),
    }

def _sector_to_form(sector):
    return {
        "name": sector.name,
        "description": sector.description,
        "is_active": "1" if sector.is_active else "0",
        "chief_ids": [str(u.id) for u in sector.chiefs_of_sector],
    }

@sectors_bp.route("/", methods=["GET"])
@permission_required("sector_index")
def index():
    """Listado de sectores con paginación y filtros."""
    name = _optional_str(request.args.get("name"))
    is_active = _optional_bool(request.args.get("is_active"))
    chief_id = _optional_int(request.args.get("chief_id"))
    sort_by = request.args.get("sort_by", "name")
    sort_dir = request.args.get("sort_dir", "asc")
    page = _optional_int(request.args.get("page")) or 1
    
    per_page = SystemSettingService.get_items_per_page()

    user_id = session.get("user_id")
    is_jefe = False
    if user_id:
        user = UserService.get(user_id)
        role = RoleService.get(user.role_id)
        if role and role.name == ROLE_JEFE_DE_SERVICIO:
            chief_id = user_id
            is_jefe = True

    sectores, total = SectorService.list(
        name=name,
        is_active=is_active,
        chief_id=chief_id,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        per_page=per_page,
    )

    jefes_por_sector = {
        sector.id: UserService.list_jefes_for_sector_form(sector_id=sector.id)
        for sector in sectores
    }

    return render_template(
        "sectors/index.html",
        sectores=sectores,
        total=total,
        page=page,
        per_page=per_page,
        jefes_para_filtro=UserService.list_jefes_for_sector_form(),
        jefes_por_sector=jefes_por_sector,
        is_jefe=is_jefe,
    )


@sectors_bp.route("/<int:sector_id>", methods=["GET"])
@permission_required("sector_show")
def show(sector_id: int):
    """
    Detalle del sector y visualización atómica de las viandas del personal:
    - Recupera el sector o retorna 404 si no existe.
    - Maneja la fecha por defecto (hoy) o la fecha elegida en el selector.
    - Consulta las viandas activas del personal mediante RequestDetailService.
    - Calcula métricas estadísticas (totales por comida y personas) en tiempo real.
    """
    try:
        sector = SectorService.get(sector_id)
    except SectorNotFoundError:
        abort(404)

    # Determinación atómica de la fecha a consultar
    today = datetime.now().date()
    is_all = request.args.get("all") == "1"
    custom_date_str = request.args.get("date")

    selected_date = today
    if custom_date_str:
        try:
            selected_date = datetime.strptime(custom_date_str, "%Y-%m-%d").date()
        except ValueError:
            selected_date = today

    # Consulta de viandas según el filtro aplicado
    if is_all:
        meals = RequestDetailService.get_sector_current_meals(
            sector_id=sector_id,
            filter_type="all"
        )
    else:
        meals = RequestDetailService.get_sector_current_meals(
            sector_id=sector_id,
            filter_type="custom",
            custom_date=selected_date
        )

    # Cálculo atómico de indicadores para el resumen
    stats = {
        "total": len(meals),
        "desayunos": sum(1 for m in meals if m.meal_type and getattr(m.meal_type, "type", getattr(m.meal_type, "name", "")) == "Desayuno"),
        "almuerzos": sum(1 for m in meals if m.meal_type and getattr(m.meal_type, "type", getattr(m.meal_type, "name", "")) == "Almuerzo"),
        "meriendas": sum(1 for m in meals if m.meal_type and getattr(m.meal_type, "type", getattr(m.meal_type, "name", "")) == "Merienda"),
        "cenas": sum(1 for m in meals if m.meal_type and getattr(m.meal_type, "type", getattr(m.meal_type, "name", "")) == "Cena"),
        "personas": len({m.personnel_id for m in meals if m.personnel_id}),
    }

    return render_template(
        "sectors/show.html",
        sector=sector,
        meals=meals,
        stats=stats,
        selected_date=selected_date,
        selected_date_str=selected_date.strftime("%Y-%m-%d"),
        today=today,
        is_all=is_all,
    )




@sectors_bp.route("/new", methods=["GET", "POST"])
@permission_required("sector_new")
def new():
    """Formulario para crear un nuevo sector."""
    if request.method == "GET":
        return render_template("sectors/new.html", **_form_context())

    # Método POST
    form_data = request.form.to_dict()
    # Gotcha crucial: si no usamos getlist, perdemos jefes múltiples
    form_data["chief_ids"] = request.form.getlist("chief_ids")
    # El estado no se edita en el formulario: los nuevos nacen activos.
    form_data["is_active"] = "1"

    # Validación Capa 1 (DTO)
    try:
        data = SectorFormDTO(**form_data)
    except ValidationError as error:
        return render_template(
            "sectors/new.html",
            **_form_context(form=form_data, errores=mensajes_en_espanol(error)),
        )

    # Validación Capa 2 (Servicio)
    try:
        sector = SectorService.create(data)
    except SectorValidationError as error:
        return render_template(
            "sectors/new.html",
            **_form_context(form=form_data, errores=codigos_en_espanol(error.errors)),
        )

    flash("Sector creado con éxito.", "success")
    return redirect(url_for("sectors.show", sector_id=sector.id))

@sectors_bp.route("/<int:sector_id>/edit", methods=["GET", "POST"])
@permission_required("sector_update")
def edit(sector_id: int):
    """Formulario para editar un sector existente."""
    try:
        sector = SectorService.get(sector_id)
    except SectorNotFoundError:
        abort(404)

    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json

    if request.method == "GET":
        form_data = _sector_to_form(sector)
        return render_template(
            "sectors/edit.html",
            sector_id=sector_id,
            **_form_context(form=form_data, sector_id=sector_id)
        )

    # Método POST
    form_data = request.form.to_dict()
    form_data["chief_ids"] = request.form.getlist("chief_ids")
    # El estado solo se cambia con Eliminar/Desactivar, no desde el formulario.
    form_data["is_active"] = "1" if sector.is_active else "0"

    try:
        data = SectorFormDTO(**form_data)
    except ValidationError as error:
        errores = mensajes_en_espanol(error)
        if is_ajax:
            return jsonify({"success": False, "errors": errores}), 422
        return render_template(
            "sectors/edit.html",
            sector_id=sector_id,
            **_form_context(form=form_data, errores=errores, sector_id=sector_id),
        )

    try:
        SectorService.update(sector_id, data)
    except SectorValidationError as error:
        errores = codigos_en_espanol(error.errors)
        if is_ajax:
            return jsonify({"success": False, "errors": errores}), 422
        return render_template(
            "sectors/edit.html",
            sector_id=sector_id,
            **_form_context(form=form_data, errores=errores, sector_id=sector_id),
        )

    flash("Sector actualizado con éxito.", "success")
    if is_ajax:
        return jsonify({"success": True, "redirect": url_for("sectors.index")})
    return redirect(url_for("sectors.index"))

@sectors_bp.route("/<int:sector_id>/delete", methods=["POST"])
@sectors_bp.route("/<int:sector_id>/toggle-active", methods=["POST"])
@permission_required("sector_destroy")
def delete(sector_id: int):
    """Cambia el estado del sector (Activar / Desactivar)."""
    try:
        new_state = SectorService.toggle_active(sector_id)
    except SectorNotFoundError:
        abort(404)
    except SectorValidationError as error:
        mensaje = codigos_en_espanol(error.errors).get(
            "is_active",
            "No se pudo cambiar el estado del sector.",
        )
        flash(mensaje, "error")
        return redirect(request.referrer or url_for("sectors.index"))

    if new_state:
        flash("Sector activado con éxito.", "success")
    else:
        flash("Sector desactivado con éxito.", "warning")

    return redirect(request.referrer or url_for("sectors.index"))
