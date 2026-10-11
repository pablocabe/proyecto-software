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
from ..helpers.form_errors import codigos_en_espanol, mensajes_en_espanol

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


def _person_to_form(person) -> dict:
    return {
        "first_name": person.first_name,
        "last_name": person.last_name,
        "dni": person.dni,
        "personnel_type_id": str(person.personnel_type_id),
        "sector_id": str(person.sector_id) if person.sector_id else "",
        "menu_type_id": str(person.menu_type_id) if person.menu_type_id else "",
        "is_active": "1" if person.is_active else "0",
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


@personnel_bp.route("/<int:person_id>")
@permission_required("personnel_show")
def show(person_id: int):
    """Ficha de detalle de una persona."""
    try:
        person = PersonnelService.get(person_id)
    except PersonnelNotFoundError:
        abort(404)
    return render_template("personnel/show.html", person=person)


@personnel_bp.route("/new", methods=["GET", "POST"])
@permission_required("personnel_new")
def new():
    """Alta de personal."""
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json
    if request.method == "POST":
        form_data = request.form.to_dict()
        form_data["is_active"] = True
        try:
            dto = PersonnelFormDTO(**form_data)
        except ValidationError as error:
            errores = mensajes_en_espanol(error)
            if is_ajax:
                return jsonify({"success": False, "errors": errores}), 422
            return render_template(
                "personnel/new.html",
                **_form_context(form=form_data, errores=errores),
            )

        try:
            PersonnelService.create(dto)
        except PersonnelValidationError as error:
            errores = codigos_en_espanol(error.errors)
            if is_ajax:
                return jsonify({"success": False, "errors": errores}), 422
            return render_template(
                "personnel/new.html",
                **_form_context(
                    form=form_data,
                    errores=errores,
                ),
            )

        flash("Persona creada con éxito.", "success")
        if is_ajax:
            return jsonify({"success": True, "redirect": url_for("personnel.index")})
        return redirect(url_for("personnel.index"))

    return render_template("personnel/new.html", **_form_context())


@personnel_bp.route("/<int:person_id>/edit", methods=["GET", "POST"])
@permission_required("personnel_update")
def edit(person_id: int):
    """Edición de personal."""
    try:
        person = PersonnelService.get(person_id)
    except PersonnelNotFoundError:
        abort(404)

    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json

    if request.method == "POST":
        form_data = request.form.to_dict()
        form_data["is_active"] = person.is_active
        try:
            dto = PersonnelFormDTO(**form_data)
        except ValidationError as error:
            errores = mensajes_en_espanol(error)
            if is_ajax:
                return jsonify({"success": False, "errors": errores}), 422
            return render_template(
                "personnel/edit.html",
                person=person,
                **_form_context(form=form_data, errores=errores),
            )

        try:
            person = PersonnelService.update(person_id, dto)
        except PersonnelNotFoundError:
            abort(404)
        except PersonnelValidationError as error:
            errores = codigos_en_espanol(error.errors)
            if is_ajax:
                return jsonify({"success": False, "errors": errores}), 422
            return render_template(
                "personnel/edit.html",
                person=person,
                **_form_context(
                    form=form_data,
                    errores=errores,
                ),
            )

        flash("Persona actualizada con éxito.", "success")
        if is_ajax:
            return jsonify({"success": True, "redirect": url_for("personnel.index")})
        return redirect(url_for("personnel.index"))

    return render_template(
        "personnel/edit.html",
        person=person,
        **_form_context(form=_person_to_form(person)),
    )


@personnel_bp.route("/<int:person_id>/delete", methods=["POST"])
@personnel_bp.route("/<int:person_id>/toggle-active", methods=["POST"])
@permission_required("personnel_destroy")
def delete(person_id: int):
    """Cambia el estado de la persona (Activar / Desactivar). No se permite borrado físico."""
    try:
        new_state = PersonnelService.toggle_active(person_id)
    except PersonnelNotFoundError:
        abort(404)

    if new_state:
        flash("Persona activada con éxito.", "success")
    else:
        flash("Persona desactivada con éxito.", "warning")

    return redirect(request.referrer or url_for("personnel.index"))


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

    summary = PersonnelService.import_from_csv(file.stream)

    msg = (
        f"Importación completada: {summary['imported_count']} personas añadidas "
        f"de {summary['total_processed']} procesadas."
    )
    if summary["rejected_count"] > 0:
        flash(f"{msg} ({summary['rejected_count']} filas con error).", "warning")
        # Mostrar los primeros 5 errores para no saturar los flashes
        for err in summary["errors"][:5]:
            flash(err, "danger")
        if len(summary["errors"]) > 5:
            flash(f"... y {len(summary['errors']) - 5} errores más.", "secondary")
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
        headers={
            "Content-Disposition": "attachment; filename=personal_hospital.csv"
        },
    )

