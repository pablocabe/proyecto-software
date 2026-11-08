"""Ajustes del sistema (enunciado §8).

Flujo: Controlador → DTO → SystemSettingService → repository.
Solo Administrador (permisos setting_show / setting_update).
"""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from pydantic import ValidationError

from core.services.system_setting_service import (
    SettingNotFoundError,
    SystemSettingService,
)
from core.utils.dates import format_clock
from core.validators.system_setting_validator import SystemSettingUpdateDTO

from ..helpers.auth import has_permission, permission_required
from ..helpers.form_errors import mensajes_en_espanol

_CLOCK_FIELDS = (
    "breakfast_start",
    "breakfast_end",
    "lunch_start",
    "lunch_end",
    "snack_start",
    "snack_end",
    "dinner_start",
    "dinner_end",
    "order_cutoff",
)

settings_bp = Blueprint("settings", __name__, url_prefix="/settings")


def _settings_to_form(settings) -> dict:
    """Convierte SystemSetting a valores de formulario (strings)."""
    form = {
        "items_per_page": str(settings.items_per_page),
        "is_maintenance": "1" if settings.is_maintenance else "0",
        "maintenance_message": settings.maintenance_message or "",
    }
    for field in _CLOCK_FIELDS:
        form[field] = format_clock(getattr(settings, field))
    return form


def _form_context(form=None, errores=None):
    """Contexto base de template: form y errores."""
    return {
        "form": form or {},
        "errores": errores or {},
    }


@settings_bp.route("/", methods=["GET", "POST"])
@permission_required("setting_show")
def edit():
    """Ver y editar la configuración única del sistema."""
    try:
        settings = SystemSettingService.get()
    except SettingNotFoundError:
        abort(404)

    if request.method == "GET":
        return render_template(
            "settings/edit.html",
            **_form_context(form=_settings_to_form(settings)),
            settings=settings,
            can_update=has_permission("setting_update"),
        )

    if not has_permission("setting_update"):
        abort(403)

    form_data = {
        "items_per_page": request.form.get("items_per_page", ""),
        "is_maintenance": request.form.get("is_maintenance", "0"),
        "maintenance_message": request.form.get("maintenance_message", ""),
    }
    for field in _CLOCK_FIELDS:
        form_data[field] = request.form.get(field, "")

    try:
        data = SystemSettingUpdateDTO(**form_data)
    except ValidationError as error:
        return render_template(
            "settings/edit.html",
            **_form_context(form=form_data, errores=mensajes_en_espanol(error)),
            settings=settings,
            can_update=True,
        )

    SystemSettingService.update(data)
    flash("Ajustes guardados correctamente.", "success")
    return redirect(url_for("settings.edit"))
