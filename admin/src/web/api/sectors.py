"""API de sectores (enunciado §9). No pisa /sectors de la app privada Jinja.

GET /api/sectors
GET /api/sectors/<sector_id>
"""

from flask import Blueprint, jsonify, request

from core.constants.roles import ROLE_SECTOR_COMEDOR, ROLE_SERVICIO_ALIMENTACION
from core.services.sector_service import SectorNotFoundError, SectorService
from web.helpers.jwt_auth import api_roles_required

sectors_api_bp = Blueprint("api_sectors", __name__, url_prefix="/api/sectors")

_SECTOR_READ_ROLES = (ROLE_SERVICIO_ALIMENTACION, ROLE_SECTOR_COMEDOR)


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
@api_roles_required(*_SECTOR_READ_ROLES)
def list_sectors():
    """Lista sectores. Por defecto solo activos; estado=todos incluye inactivos."""
    estado = (request.args.get("estado") or "activo").strip().lower()

    if estado == "activo":
        sectors = SectorService.list_active()
    elif estado == "todos":
        sectors, _total = SectorService.list(
            is_active=None,
            sort_by="name",
            sort_dir="asc",
            page=1,
            per_page=500,
        )
    else:
        return (
            jsonify(
                {
                    "error": {
                        "code": "validation_error",
                        "message": "Parámetro estado inválido. Usá 'activo' o 'todos'.",
                        "fields": {"estado": ["Debe ser 'activo' o 'todos'."]},
                    }
                }
            ),
            400,
        )

    return jsonify({"data": [_sector_dict(s) for s in sectors]}), 200


@sectors_api_bp.get("/<int:sector_id>")
@api_roles_required(*_SECTOR_READ_ROLES)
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
