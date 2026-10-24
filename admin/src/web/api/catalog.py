"""Catálogos y configuración para las interfaces operativas (enunciado §9).

GET /api/menu-types
GET /api/personnel-types
GET /api/configuration
"""

from flask import Blueprint, jsonify

from core.services.meal_type_service import MealTypeService
from core.services.menu_type_service import MenuTypeService
from core.services.personnel_type_service import PersonnelTypeService
from core.services.system_setting_service import (
    SettingNotFoundError,
    SystemSettingService,
)
from web.helpers.jwt_auth import api_permission_required

catalog_api_bp = Blueprint("api_catalog", __name__, url_prefix="/api")


@catalog_api_bp.get("/menu-types")
@api_permission_required("catalog_index")
def list_menu_types():
    """Listado completo de tipos de menú predefinidos."""
    items = [
        {"id": menu_type.id, "name": menu_type.name}
        for menu_type in MenuTypeService.list_all()
    ]
    return jsonify({"data": items}), 200


@catalog_api_bp.get("/personnel-types")
@api_permission_required("catalog_index")
def list_personnel_types():
    """Listado completo de tipos de personal predefinidos."""
    items = [
        {"id": personnel_type.id, "name": personnel_type.name}
        for personnel_type in PersonnelTypeService.list_all()
    ]
    return jsonify({"data": items}), 200


@catalog_api_bp.get("/meal-types")
@api_permission_required("catalog_index")
def list_meal_types():
    """Listado completo de tipos de comidas (Desayuno, Almuerzo, Merienda, Cena)."""
    meals = MealTypeService.list_all()
    items = [{"id": m.id, "name": m.type} for m in meals]
    return jsonify({"data": items}), 200


@catalog_api_bp.get("/configuration")
@api_permission_required("setting_show")
def get_configuration():
    """Parámetros generales útiles para las interfaces operativas."""
    try:
        settings = SystemSettingService.get()
    except SettingNotFoundError:
        return (
            jsonify(
                {
                    "error": {
                        "code": "not_found",
                        "message": "No hay configuración del sistema.",
                    }
                }
            ),
            404,
        )

    return (
        jsonify(
            {
                "items_per_page": settings.items_per_page,
                "is_maintenance": settings.is_maintenance,
                "maintenance_message": settings.maintenance_message or "",
            }
        ),
        200,
    )
