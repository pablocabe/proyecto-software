"""CRUD web de personal del hospital y carga masiva por CSV.

Flujo: Controlador -> DTO (capa 1) -> PersonnelService (capa 2) -> repositorios.
Gates: @permission_required con patrón personnel_*.
"""

from math import ceil

from flask import (
    Blueprint,
    Response,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from pydantic import ValidationError

from core.constants.personnel_types import PERSONNEL_TYPE_RESIDENTE
from core.services.menu_type_service import MenuTypeService
from core.services.personnel_service import (
    PersonnelNotFoundError,
    PersonnelService,
    PersonnelValidationError,
)
from core.services.personnel_type_service import PersonnelTypeService
from core.services.sector_service import SectorService
from core.validators.personnel_validator import PersonnelFormDTO

from ..helpers.auth import permission_required
from ..helpers.form_errors import (
    codigos_en_espanol,
    items_en_espanol,
    mensajes_en_espanol,
)
from ..helpers.http import wants_json

from core.services.system_setting_service import SystemSettingService

personnel_bp = Blueprint("personnel", __name__, url_prefix="/personnel")


def _form_context(form=None, errores=None):
    """Contexto con listas para los desplegables de tipos y sectores."""
    pt_types = PersonnelTypeService.list_all()
    residente_type_id = next(
        (pt.id for pt in pt_types if pt.name == PERSONNEL_TYPE_RESIDENTE),
        None,
    )
    return {
        "form": form or {},
        "errores": errores or {},
        "personnel_types": pt_types,
        "menu_types": MenuTypeService.list_all(),
        "sectors": SectorService.list_active(),
        "residente_type_id": residente_type_id,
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


@personnel_bp.route("/")
@permission_required("personnel_index")
def index():
    """Listado paginado con filtros combinables y ordenamiento."""
    dni = _optional_str("dni")
    name = _optional_str("name")
    sector_id = _optional_int("sector_id")
    personnel_type_id = _optional_int("personnel_type_id")
    is_active = _optional_bool("is_active")
    sort_by = request.args.get("sort_by", "created_at").strip() or "created_at"
    sort_dir = request.args.get("sort_dir", "desc").strip() or "desc"
    page = _optional_int("page") or 1

    per_page = SystemSettingService.get_items_per_page()

    personnel_list, total = PersonnelService.list(
        dni=dni,
        name=name,
        sector_id=sector_id,
        personnel_type_id=personnel_type_id,
        is_active=is_active,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        per_page=per_page,
    )
    total_pages = max(1, ceil(total / per_page)) if total else 1

    form_ctx = _form_context()
    return render_template(
        "personnel/index.html",
        personnel=personnel_list,
        total=total,
        page=page,
        total_pages=total_pages,
        per_page=per_page,
        filters={
            "dni": dni or "",
            "name": name or "",
            "sector_id": request.args.get("sector_id", ""),
            "personnel_type_id": request.args.get("personnel_type_id", ""),
            "is_active": request.args.get("is_active", ""),
            "sort_by": sort_by,
            "sort_dir": sort_dir,
        },
        **form_ctx,
    )


@personnel_bp.route("/new", methods=["POST"])
@permission_required("personnel_new")
def new():
    """Alta desde el modal del listado. No hay pantalla /new."""
    quiere_json = wants_json()
    form_data = request.form.to_dict()
    form_data["is_active"] = True
    try:
        dto = PersonnelFormDTO(**form_data)
    except ValidationError as error:
        errores = mensajes_en_espanol(error)
        if quiere_json:
            return jsonify({"success": False, "errors": errores}), 422
        for mensaje in errores.values():
            flash(mensaje, "error")
        return redirect(url_for("personnel.index"))

    try:
        PersonnelService.create(dto)
    except PersonnelValidationError as error:
        errores = codigos_en_espanol(error.errors)
        if quiere_json:
            return jsonify({"success": False, "errors": errores}), 422
        for mensaje in errores.values():
            flash(mensaje, "error")
        return redirect(url_for("personnel.index"))

    flash("Persona creada con éxito.", "success")
    if quiere_json:
        return jsonify({"success": True, "redirect": url_for("personnel.index")})
    return redirect(url_for("personnel.index"))


@personnel_bp.route("/<int:person_id>/edit", methods=["POST"])
@permission_required("personnel_update")
def edit(person_id: int):
    """Edición desde el modal. No hay pantalla /edit."""
    try:
        person = PersonnelService.get(person_id)
    except PersonnelNotFoundError:
        abort(404)

    quiere_json = wants_json()
    form_data = request.form.to_dict()
    form_data["is_active"] = person.is_active
    try:
        dto = PersonnelFormDTO(**form_data)
    except ValidationError as error:
        errores = mensajes_en_espanol(error)
        if quiere_json:
            return jsonify({"success": False, "errors": errores}), 422
        for mensaje in errores.values():
            flash(mensaje, "error")
        return redirect(url_for("personnel.index"))

    try:
        PersonnelService.update(person_id, dto)
    except PersonnelNotFoundError:
        abort(404)
    except PersonnelValidationError as error:
        errores = codigos_en_espanol(error.errors)
        if quiere_json:
            return jsonify({"success": False, "errors": errores}), 422
        for mensaje in errores.values():
            flash(mensaje, "error")
        return redirect(url_for("personnel.index"))

    flash("Persona actualizada con éxito.", "success")
    if quiere_json:
        return jsonify({"success": True, "redirect": url_for("personnel.index")})
    return redirect(url_for("personnel.index"))


@personnel_bp.route("/<int:person_id>/delete", methods=["POST"])
@personnel_bp.route("/<int:person_id>/toggle-active", methods=["POST"])
@permission_required("personnel_destroy")
def delete(person_id: int):
    """Baja de personal o reactivación. Si tiene historial se desactiva, si no se borra
    físicamente."""
    try:
        person = PersonnelService.get(person_id)
    except PersonnelNotFoundError:
        abort(404)

    if not person.is_active:
        # Si estaba inactivo, la acción es Activar
        PersonnelService.toggle_active(person_id)
        flash("Persona activada con éxito.", "success")
    else:
        # Si estaba activo, la acción es dar de baja (destroy)
        action = PersonnelService.destroy(person_id)
        if action == "deleted":
            flash("Persona eliminada del sistema con éxito.", "success")
        else:
            flash(
                "La persona tiene operaciones asociadas en el historial; fue desactivada.",
                "warning",
            )

    return redirect(request.referrer or url_for("personnel.index"))


def _flash_csv_row_error(err: dict) -> None:
    """Traduce un error de fila del CSV a español y lo muestra en flash."""
    prefix = f"Fila {err['row']} (DNI {err['dni']}): "
    kind = err.get("kind")
    if kind == "business":
        msgs = codigos_en_espanol(err.get("errors") or {}, ctx=err.get("ctx"))
        detail = "; ".join(msgs.values()) if msgs else "Revisá esta fila."
    elif kind == "pydantic":
        msgs = items_en_espanol(err.get("errors") or [])
        detail = "; ".join(msgs.values()) if msgs else "Revisá esta fila."
    else:
        detail = err.get("message") or "No se pudo importar esta fila."
    flash(prefix + detail, "danger")


@personnel_bp.route("/import-csv", methods=["POST"])
@permission_required("personnel_new")
def import_csv():
    """Importación masiva desde archivo CSV."""
    if "csv_file" not in request.files:
        flash("No se seleccionó ningún archivo.", "error")
        return redirect(url_for("personnel.index"))

    file = request.files["csv_file"]
    if not file.filename or not file.filename.lower().endswith(".csv"):
        flash("El archivo debe tener formato .csv.", "error")
        return redirect(url_for("personnel.index"))

    try:
        summary = PersonnelService.import_from_csv(file.stream)
    except UnicodeDecodeError:
        flash("El archivo debe estar codificado en UTF-8.", "error")
        return redirect(url_for("personnel.index"))
    except PersonnelValidationError as error:
        errores = codigos_en_espanol(error.errors, ctx=getattr(error, "ctx", None))
        mensaje = errores.get("form") or next(
            iter(errores.values()),
            "No se pudo importar el CSV.",
        )
        flash(mensaje, "error")
        return redirect(url_for("personnel.index"))

    msg = (
        f"Importación completada: {summary['imported_count']} personas añadidas "
        f"de {summary['total_processed']} procesadas."
    )
    if summary["rejected_count"] > 0:
        flash(f"{msg} ({summary['rejected_count']} filas con error).", "warning")
        for err in summary["errors"]:
            _flash_csv_row_error(err)
    else:
        flash(msg, "success")

    return redirect(url_for("personnel.index"))


@personnel_bp.route("/export-csv", methods=["GET"])
@permission_required("personnel_index")
def export_csv():
    """Descarga de personal en formato CSV con codificación UTF-8 BOM."""
    csv_bytes = PersonnelService.export_to_csv()
    return Response(
        csv_bytes,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=personal_hospital.csv"},
    )
