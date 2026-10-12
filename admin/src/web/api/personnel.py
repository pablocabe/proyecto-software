"""API de personal (enunciado §9).

GET  /api/personnel             — buscar y listar personal (Jefe: solo su sector + residentes)
GET  /api/personnel/<person_id> — obtener una persona
GET  /api/sectors/<sector_id>/personnel — listar el personal de un sector
"""

from flask import Blueprint, g, jsonify, request

from core.constants.personnel_types import PERSONNEL_TYPE_RESIDENTE
from core.constants.roles import (
    ROLE_JEFE_DE_SERVICIO,
    ROLE_SECTOR_COMEDOR,
    ROLE_SERVICIO_ALIMENTACION,
)
from core.database import db
from core.models.personnel import Personnel
from core.models.personnel_type import PersonnelType
from core.services.personnel_service import PersonnelNotFoundError, PersonnelService
from web.helpers.jwt_auth import api_auth_required, api_roles_required

personnel_api_bp = Blueprint("api_personnel", __name__, url_prefix="/api")

_ALL_OPERATIVE_ROLES = (
    ROLE_JEFE_DE_SERVICIO,
    ROLE_SERVICIO_ALIMENTACION,
    ROLE_SECTOR_COMEDOR,
)


def _personnel_dict(p: Personnel) -> dict:
    return {
        "id": p.id,
        "first_name": p.first_name,
        "last_name": p.last_name,
        "dni": p.dni,
        "is_active": p.is_active,
        "sector_id": p.sector_id,
        "sector_name": p.sector.name if p.sector else None,
        "personnel_type_id": p.personnel_type_id,
        "personnel_type_name": p.personnel_type.name if p.personnel_type else None,
        "menu_type_id": p.menu_type_id,
        "menu_type_name": p.menu_type.name if p.menu_type else None,
    }


@personnel_api_bp.get("/personnel")
@api_roles_required(*_ALL_OPERATIVE_ROLES)
def list_personnel():
    """
    GET /api/personnel — buscar y listar personal
    Regla de negocio:
    - Jefe de Servicio: solo ve personal con asignación vigente en su propio sector y residentes.
    - Alimentación y Comedor: pueden buscar en todos los sectores.
    - Por defecto solo personas activas.
    """
    user = g.api_user
    dni = request.args.get("dni")
    name = request.args.get("name")
    estado = request.args.get("estado", "activo").strip().lower()
    is_active = True if estado == "activo" else (None if estado == "todos" else False)

    page = max(1, request.args.get("page", 1, type=int))
    per_page = request.args.get("per_page", 25, type=int)
    per_page = per_page if 1 <= per_page <= 100 else 25

    role_name = user.role.name if user.role else None

    # Consulta base con SQLAlchemy
    query = db.session.query(Personnel)

    if is_active is not None:
        query = query.filter(Personnel.is_active.is_(is_active))

    if dni:
        query = query.filter(Personnel.dni.ilike(f"%{dni.strip()}%"))

    if name:
        term = f"%{name.strip()}%"
        query = query.filter(
            (Personnel.first_name.ilike(term)) | (Personnel.last_name.ilike(term))
        )

    # Scoping por rol
    if role_name == ROLE_JEFE_DE_SERVICIO:
        residente_type = db.session.query(PersonnelType).filter_by(name=PERSONNEL_TYPE_RESIDENTE).first()
        residente_type_id = residente_type.id if residente_type else None

        if user.sector_id and residente_type_id:
            query = query.filter(
                (Personnel.sector_id == user.sector_id)
                | (Personnel.personnel_type_id == residente_type_id)
            )
        elif user.sector_id:
            query = query.filter(Personnel.sector_id == user.sector_id)
        else:
            return jsonify({"page": 1, "per_page": per_page, "total": 0, "total_pages": 1, "data": []}), 200
    else:
        sector_id = request.args.get("sector_id", type=int)
        if sector_id:
            query = query.filter(Personnel.sector_id == sector_id)

    personnel_type_id = request.args.get("personnel_type_id", type=int)
    if personnel_type_id:
        query = query.filter(Personnel.personnel_type_id == personnel_type_id)

    total = query.count()
    items = query.order_by(Personnel.last_name.asc(), Personnel.first_name.asc()).offset((page - 1) * per_page).limit(per_page).all()

    return jsonify({
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": max(1, (total + per_page - 1) // per_page),
        "data": [_personnel_dict(p) for p in items]
    }), 200


@personnel_api_bp.get("/personnel/<int:person_id>")
@api_roles_required(*_ALL_OPERATIVE_ROLES)
def get_person(person_id: int):
    """
    GET /api/personnel/{person_id} — obtener una persona
    Regla: si es Jefe de Servicio, solo si pertenece a su sector o es de tipo Residente.
    """
    person = db.session.get(Personnel, person_id)
    if not person:
        return jsonify({"error": {"code": "not_found", "message": "La persona no existe."}}), 404

    user = g.api_user
    role_name = user.role.name if user.role else None

    if role_name == ROLE_JEFE_DE_SERVICIO:
        is_in_sector = user.sector_id and person.sector_id == user.sector_id
        is_resident = person.personnel_type and person.personnel_type.name == PERSONNEL_TYPE_RESIDENTE
        if not (is_in_sector or is_resident):
            return jsonify({
                "error": {
                    "code": "forbidden",
                    "message": "No tiene permisos para ver personal de otro sector."
                }
            }), 403

    return jsonify(_personnel_dict(person)), 200


@personnel_api_bp.get("/sectors/<int:sector_id>/personnel")
@api_roles_required(*_ALL_OPERATIVE_ROLES)
def list_sector_personnel(sector_id: int):
    """
    GET /api/sectors/{sector_id}/personnel — listar el personal de un sector
    Regla: Jefe de Servicio solo puede pedir su propio sector.
    """
    user = g.api_user
    role_name = user.role.name if user.role else None

    if role_name == ROLE_JEFE_DE_SERVICIO and user.sector_id != sector_id:
        return jsonify({
            "error": {
                "code": "forbidden",
                "message": "No tiene permisos para consultar el personal de otro sector."
            }
        }), 403

    page = max(1, request.args.get("page", 1, type=int))
    per_page = request.args.get("per_page", 25, type=int)
    per_page = per_page if 1 <= per_page <= 100 else 25

    query = db.session.query(Personnel).filter(
        Personnel.sector_id == sector_id,
        Personnel.is_active.is_(True)
    )

    total = query.count()
    items = query.order_by(Personnel.last_name.asc(), Personnel.first_name.asc()).offset((page - 1) * per_page).limit(per_page).all()

    return jsonify({
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": max(1, (total + per_page - 1) // per_page),
        "data": [_personnel_dict(p) for p in items]
    }), 200

