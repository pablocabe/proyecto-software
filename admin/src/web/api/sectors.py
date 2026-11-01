"""API de sectores (enunciado §9). No pisa /sectors de la app privada Jinja.

GET /api/sectors
GET /api/sectors/<sector_id>
"""

from flask import Blueprint, jsonify, request

from core.services.sector_service import SectorNotFoundError, SectorService
from core.services.system_setting_service import SystemSettingService
from web.helpers.jwt_auth import api_permission_required

sectors_api_bp = Blueprint("api_sectors", __name__, url_prefix="/api/sectors")


def _sector_dict(sector) -> dict:
    return {
        "id": sector.id,
        "name": sector.name,
        "description": sector.description,
        "is_active": sector.is_active,
        "estado": "activo" if sector.is_active else "inactivo",
    }


@sectors_api_bp.get("")
@sectors_api_bp.get("/")
@api_permission_required("sector_show")
def list_sectors():
    """Lista sectores paginados. Por defecto solo activos; estado=todos incluye inactivos."""
    estado = (request.args.get("estado") or "activo").strip().lower()

    if estado == "activo":
        is_active = True
    elif estado == "todos":
        is_active = None
    else:
        return (
            jsonify(
                {
                    "error": {
                        "code": "bad_request",
                        "message": "Parámetro estado inválido. Usá 'activo' o 'todos'.",
                        "fields": {"estado": ["Debe ser 'activo' o 'todos'."]},
                    }
                }
            ),
            400,
        )

    page = max(1, request.args.get("page", default=1, type=int))
    max_pp = SystemSettingService.get_items_per_page()
    req_pp = request.args.get("per_page", type=int)
    per_page = req_pp if (req_pp and 1 <= req_pp <= max_pp) else max_pp

    sectors, total = SectorService.list(
        is_active=is_active,
        sort_by="name",
        sort_dir="asc",
        page=page,
        per_page=per_page,
    )

    return (
        jsonify(
            {
                "data": [_sector_dict(s) for s in sectors],
                "meta": {
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "total_pages": (max(1, (total + per_page - 1) // per_page) if total else 1),
                },
            }
        ),
        200,
    )


@sectors_api_bp.get("/<int:sector_id>")
@api_permission_required("sector_show")
def get_sector(sector_id: int):
    """Detalle de un sector (activo o inactivo) para trazabilidad."""
    try:
        sector = SectorService.get(sector_id)
    except SectorNotFoundError:
        return (
            jsonify(
                {
                    "error": {
                        "code": "not_found",
                        "message": "El sector no existe.",
                    }
                }
            ),
            404,
        )

    return jsonify(_sector_dict(sector)), 200
