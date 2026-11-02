"""CRUD web de sectores.

Flujo: Controlador → DTO (capa 1) → SectorService (capa 2) → repos vía servicios.
Español solo acá / form_errors. Gates: login + permisos user_*.
"""


from flask import (
    Blueprint,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from pydantic import ValidationError

from core.constants.roles import ROLE_JEFE_DE_SERVICIO
from core.services.role_service import RoleService
from core.services.sector_service import (
    SectorService,
    SectorValidationError,
    SectorNotFoundError,
)
from core.services.system_setting_service import SystemSettingService
from core.services.user_service import UserService
from core.validators.sector_validator import SectorFormDTO

from ..helpers.auth import permission_required
from ..helpers.form_errors import codigos_en_espanol, mensajes_en_espanol
from ..helpers.http import wants_json

sectors_bp = Blueprint("sectors", __name__, url_prefix="/sectors")


def _optional_str(value: str | None) -> str | None:
    return value.strip() if value and value.strip() else None


def _optional_int(value: str | None) -> int | None:
    return int(value) if value and value.strip().isdigit() else None


def _optional_bool(value: str | None) -> bool | None:
    if value is None:
        return None
    return str(value).strip() in ("1", "true", "True")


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
        # Filtro: jefes con sector (incl. bloqueados). Alta: solo libres activos.
        jefes_para_filtro=UserService.list_assigned_jefes(),
        jefes_libres=UserService.list_jefes_for_sector_form(),
        jefes_por_sector=jefes_por_sector,
        is_jefe=is_jefe,
    )


@sectors_bp.route("/new", methods=["POST"])
@permission_required("sector_new")
def new():
    """Alta desde el modal del listado. No hay pantalla /new."""
    quiere_json = wants_json()
    form_data = request.form.to_dict()
    # Gotcha crucial: si no usamos getlist, perdemos jefes múltiples
    form_data["chief_ids"] = request.form.getlist("chief_ids")
    # El estado no se edita en el formulario: los nuevos nacen activos.
    form_data["is_active"] = "1"

    try:
        data = SectorFormDTO(**form_data)
    except ValidationError as error:
        errores = mensajes_en_espanol(error)
        if quiere_json:
            return jsonify({"success": False, "errors": errores}), 422
        for mensaje in errores.values():
            flash(mensaje, "error")
        return redirect(url_for("sectors.index"))

    try:
        SectorService.create(data)
    except SectorValidationError as error:
        errores = codigos_en_espanol(error.errors)
        if quiere_json:
            return jsonify({"success": False, "errors": errores}), 422
        for mensaje in errores.values():
            flash(mensaje, "error")
        return redirect(url_for("sectors.index"))

    flash("Sector creado con éxito.", "success")
    if quiere_json:
        return jsonify({"success": True, "redirect": url_for("sectors.index")})
    return redirect(url_for("sectors.index"))


@sectors_bp.route("/<int:sector_id>/edit", methods=["POST"])
@permission_required("sector_update")
def edit(sector_id: int):
    """Edición desde el modal. No hay pantalla /edit."""
    try:
        sector = SectorService.get(sector_id)
    except SectorNotFoundError:
        abort(404)

    quiere_json = wants_json()
    form_data = request.form.to_dict()
    form_data["chief_ids"] = request.form.getlist("chief_ids")
    # El estado solo se cambia con Activar/Desactivar, no desde el formulario.
    form_data["is_active"] = "1" if sector.is_active else "0"

    try:
        data = SectorFormDTO(**form_data)
    except ValidationError as error:
        errores = mensajes_en_espanol(error)
        if quiere_json:
            return jsonify({"success": False, "errors": errores}), 422
        for mensaje in errores.values():
            flash(mensaje, "error")
        return redirect(url_for("sectors.index"))

    try:
        SectorService.update(sector_id, data)
    except SectorValidationError as error:
        errores = codigos_en_espanol(error.errors)
        if quiere_json:
            return jsonify({"success": False, "errors": errores}), 422
        for mensaje in errores.values():
            flash(mensaje, "error")
        return redirect(url_for("sectors.index"))

    flash("Sector actualizado con éxito.", "success")
    if quiere_json:
        return jsonify({"success": True, "redirect": url_for("sectors.index")})
    return redirect(url_for("sectors.index"))


@sectors_bp.route("/<int:sector_id>/delete", methods=["POST"])
@sectors_bp.route("/<int:sector_id>/toggle-active", methods=["POST"])
@permission_required("sector_destroy")
def delete(sector_id: int):
    """Baja de sector o reactivación. Si tiene historial se desactiva, si no se borra
    físicamente."""
    try:
        sector = SectorService.get(sector_id)
    except SectorNotFoundError:
        abort(404)

    if not sector.is_active:
        # Si estaba inactivo, la acción es Activar
        try:
            SectorService.toggle_active(sector_id)
            flash("Sector activado con éxito.", "success")
        except SectorValidationError as error:
            mensaje = codigos_en_espanol(error.errors).get(
                "is_active",
                "No se pudo activar el sector.",
            )
            flash(mensaje, "error")
    else:
        # Si estaba activo, la acción es dar de baja (destroy)
        try:
            action = SectorService.destroy(sector_id)
            if action == "deleted":
                flash("Sector eliminado del sistema con éxito.", "success")
            else:
                flash(
                    "El sector tiene operaciones asociadas en el historial; fue desactivado.",
                    "warning",
                )
        except SectorValidationError as error:
            mensaje = codigos_en_espanol(error.errors).get(
                "is_active",
                "No se pudo eliminar el sector.",
            )
            flash(mensaje, "error")

    return redirect(request.referrer or url_for("sectors.index"))
