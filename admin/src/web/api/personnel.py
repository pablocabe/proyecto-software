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

"""API de personal (enunciado §9).

GET    /api/personnel
POST   /api/personnel
GET    /api/personnel/<person_id>
PUT    /api/personnel/<person_id>
DELETE /api/personnel/<person_id>
GET    /api/sectors/<sector_id>/personnel

Reutiliza PersonnelService. Scoping del Jefe en el service (no en el cliente).
"""

from __future__ import annotations

from datetime import date
from math import ceil

from flask import Blueprint, g, jsonify, request
from pydantic import ValidationError

from core.constants.roles import (
    ROLE_JEFE_DE_SERVICIO,
    ROLE_SECTOR_COMEDOR,
    ROLE_SERVICIO_ALIMENTACION,
)
from core.models.personnel import Personnel
from core.services.personnel_service import (
    PersonnelForbiddenError,
    PersonnelNotFoundError,
    PersonnelService,
    PersonnelValidationError,
)
from core.services.sector_service import SectorNotFoundError
from core.services.system_setting_service import SystemSettingService
from core.validators.personnel_validator import PersonnelFormDTO
from web.helpers.jwt_auth import api_roles_required

personnel_api_bp = Blueprint("api_personnel", __name__, url_prefix="/api/personnel")
sector_personnel_api_bp = Blueprint(
    "api_sector_personnel", __name__, url_prefix="/api/sectors"
)

_READ_ROLES = (
    ROLE_JEFE_DE_SERVICIO,
    ROLE_SERVICIO_ALIMENTACION,
    ROLE_SECTOR_COMEDOR,
)
_WRITE_ROLES = (ROLE_JEFE_DE_SERVICIO, ROLE_SERVICIO_ALIMENTACION)

_MAX_PER_PAGE = 25
_SORT_FIELDS = frozenset({"name", "dni", "created_at"})


def _error(code: str, message: str, *, fields: dict | None = None, status: int = 400):
    payload: dict = {"error": {"code": code, "message": message}}
    if fields is not None:
        payload["error"]["fields"] = fields
    return jsonify(payload), status


def _validation_error_payload(error: ValidationError) -> dict:
    fields: dict[str, list[str]] = {}
    for item in error.errors():
        campo = str(item["loc"][0]) if item["loc"] else "body"
        fields.setdefault(campo, []).append(item.get("msg", "Campo inválido"))
    return {
        "error": {
            "code": "validation_error",
            "message": "Datos de entrada inválidos.",
            "fields": fields,
        }
    }


def _business_error_response(error: PersonnelValidationError):
    """409 si DNI duplicado; 400 para el resto de códigos de capa 2."""
    if error.errors.get("dni") == "dni_taken":
        return _error(
            "dni_taken",
            "Ya existe una persona con ese DNI.",
            fields={"dni": ["dni_taken"]},
            status=409,
        )
    return _error(
        "validation_error",
        "Datos de entrada inválidos.",
        fields={k: [v] for k, v in error.errors.items()},
        status=400,
    )


def _person_dict(person: Personnel) -> dict:
    sector = None
    if person.sector_id is not None:
        sector = {
            "id": person.sector.id if person.sector else person.sector_id,
            "name": person.sector.name if person.sector else None,
        }
    ptype = person.personnel_type
    menu = person.menu_type
    return {
        "id": person.id,
        "dni": person.dni,
        "first_name": person.first_name,
        "last_name": person.last_name,
        "is_active": person.is_active,
        "estado": "activo" if person.is_active else "inactivo",
        "personnel_type": (
            {"id": ptype.id, "name": ptype.name}
            if ptype
            else {"id": person.personnel_type_id, "name": None}
        ),
        "sector": sector,
        "menu_type": (
            {"id": menu.id, "name": menu.name}
            if menu
            else (
                {"id": person.menu_type_id, "name": None}
                if person.menu_type_id
                else None
            )
        ),
        "created_at": person.created_at.isoformat() if person.created_at else None,
        "updated_at": person.updated_at.isoformat() if person.updated_at else None,
    }


def _parse_page_args():
    """page / per_page con tope 25. Devuelve (page, per_page) o response de error."""
    try:
        page = int(request.args.get("page", 1))
    except (TypeError, ValueError):
        return None, _error(
            "validation_error",
            "Parámetros de paginación inválidos.",
            fields={"page": ["Debe ser un entero."]},
        )
    raw_per_page = request.args.get("per_page")
    if raw_per_page is None:
        per_page = min(SystemSettingService.get_items_per_page(), _MAX_PER_PAGE)
    else:
        try:
            per_page = int(raw_per_page)
        except (TypeError, ValueError):
            return None, _error(
                "validation_error",
                "Parámetros de paginación inválidos.",
                fields={"per_page": ["Debe ser un entero."]},
            )

    if page < 1:
        return None, _error(
            "validation_error",
            "Parámetros de paginación inválidos.",
            fields={"page": ["Debe ser mayor o igual a 1."]},
        )
    if per_page < 1 or per_page > _MAX_PER_PAGE:
        return None, _error(
            "validation_error",
            "Parámetros de paginación inválidos.",
            fields={"per_page": [f"Debe estar entre 1 y {_MAX_PER_PAGE}."]},
        )
    return (page, per_page), None


def _parse_estado() -> tuple[bool | None | object, object | None]:
    """Por defecto solo activos. Devuelve (is_active, error_response)."""
    raw = (request.args.get("estado") or "activo").strip().lower()
    if raw == "activo":
        return True, None
    if raw == "inactivo":
        return False, None
    if raw == "todos":
        return None, None
    return object(), _error(
        "validation_error",
        "Parámetro estado inválido. Usá 'activo', 'inactivo' o 'todos'.",
        fields={"estado": ["Debe ser 'activo', 'inactivo' o 'todos'."]},
    )


def _parse_optional_int(name: str) -> tuple[int | None | object, object | None]:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return None, None
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return object(), _error(
            "validation_error",
            "Filtros inválidos.",
            fields={name: ["Debe ser un entero."]},
        )
    if value < 1:
        return object(), _error(
            "validation_error",
            "Filtros inválidos.",
            fields={name: ["Debe ser mayor o igual a 1."]},
        )
    return value, None


def _parse_sort() -> tuple[tuple[str, str] | None, object | None]:
    sort_by = (request.args.get("sort_by") or "name").strip().lower()
    sort_dir = (request.args.get("sort_dir") or "asc").strip().lower()
    if sort_by not in _SORT_FIELDS:
        return None, _error(
            "validation_error",
            "Parámetro sort_by inválido.",
            fields={"sort_by": [f"Valores: {', '.join(sorted(_SORT_FIELDS))}."]},
        )
    if sort_dir not in {"asc", "desc"}:
        return None, _error(
            "validation_error",
            "Parámetro sort_dir inválido.",
            fields={"sort_dir": ["Debe ser 'asc' o 'desc'."]},
        )
    return (sort_by, sort_dir), None


def _paginated_response(items: list[Personnel], total: int, page: int, per_page: int):
    return (
        jsonify(
            {
                "data": [_person_dict(p) for p in items],
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total": total,
                    "pages": ceil(total / per_page) if per_page else 0,
                },
            }
        ),
        200,
    )


def _dto_from_body(*, default_active: bool | None = None) -> PersonnelFormDTO:
    body = request.get_json(silent=True)
    if body is None:
        raise ValueError("invalid_json")
    if not isinstance(body, dict):
        raise ValueError("invalid_json")
    payload = dict(body)
    if "is_active" not in payload and default_active is not None:
        payload["is_active"] = default_active
    return PersonnelFormDTO(**payload)


@personnel_api_bp.get("")
@personnel_api_bp.get("/")
@api_roles_required(*_READ_ROLES)
def list_personnel():
    """Buscar y listar personal (scoping Jefe en service)."""
    page_args, err = _parse_page_args()
    if err:
        return err
    page, per_page = page_args

    is_active, err = _parse_estado()
    if err:
        return err

    sector_id, err = _parse_optional_int("sector_id")
    if err:
        return err
    personnel_type_id, err = _parse_optional_int("personnel_type_id")
    if err:
        return err

    sort, err = _parse_sort()
    if err:
        return err
    sort_by, sort_dir = sort

    dni = (request.args.get("dni") or "").strip() or None
    name = (request.args.get("name") or "").strip() or None

    try:
        items, total = PersonnelService.list_for_actor(
            g.api_user,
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
    except PersonnelForbiddenError:
        return _error(
            "forbidden",
            "No tenés permisos para esta operación.",
            status=403,
        )
    except PersonnelValidationError as error:
        return _business_error_response(error)

    return _paginated_response(items, total, page, per_page)


@personnel_api_bp.get("/<int:person_id>")
@api_roles_required(*_READ_ROLES)
def get_personnel(person_id: int):
    try:
        person = PersonnelService.get_for_actor(g.api_user, person_id)
    except PersonnelNotFoundError:
        return _error("not_found", "La persona no existe.", status=404)
    except PersonnelForbiddenError:
        return _error(
            "forbidden",
            "No tenés permisos para ver esta persona.",
            status=403,
        )
    return jsonify(_person_dict(person)), 200


@personnel_api_bp.post("")
@personnel_api_bp.post("/")
@api_roles_required(*_WRITE_ROLES)
def create_personnel():
    try:
        dto = _dto_from_body(default_active=True)
    except ValueError:
        return _error(
            "invalid_json",
            "Se esperaba un cuerpo JSON con los datos de la persona.",
        )
    except ValidationError as error:
        return jsonify(_validation_error_payload(error)), 400

    try:
        person = PersonnelService.create_for_actor(g.api_user, dto)
    except PersonnelForbiddenError:
        return _error(
            "forbidden",
            "No tenés permisos para crear esta persona.",
            status=403,
        )
    except PersonnelValidationError as error:
        return _business_error_response(error)

    return jsonify(_person_dict(person)), 201


@personnel_api_bp.put("/<int:person_id>")
@api_roles_required(*_WRITE_ROLES)
def update_personnel(person_id: int):
    try:
        existing = PersonnelService.get(person_id)
    except PersonnelNotFoundError:
        return _error("not_found", "La persona no existe.", status=404)

    try:
        dto = _dto_from_body(default_active=existing.is_active)
    except ValueError:
        return _error(
            "invalid_json",
            "Se esperaba un cuerpo JSON con los datos de la persona.",
        )
    except ValidationError as error:
        return jsonify(_validation_error_payload(error)), 400

    try:
        person = PersonnelService.update_for_actor(g.api_user, person_id, dto)
    except PersonnelNotFoundError:
        return _error("not_found", "La persona no existe.", status=404)
    except PersonnelForbiddenError:
        return _error(
            "forbidden",
            "No tenés permisos para modificar esta persona.",
            status=403,
        )
    except PersonnelValidationError as error:
        return _business_error_response(error)

    return jsonify(_person_dict(person)), 200


@personnel_api_bp.delete("/<int:person_id>")
@api_roles_required(*_WRITE_ROLES)
def delete_personnel(person_id: int):
    try:
        action = PersonnelService.destroy_for_actor(g.api_user, person_id)
    except PersonnelNotFoundError:
        return _error("not_found", "La persona no existe.", status=404)
    except PersonnelForbiddenError:
        return _error(
            "forbidden",
            "No tenés permisos para eliminar esta persona.",
            status=403,
        )

    if action == "deleted":
        message = "Persona eliminada."
    else:
        message = "Persona desactivada porque tiene historial asociado."
    return jsonify({"message": message, "action": action}), 200


@sector_personnel_api_bp.get("/<int:sector_id>/personnel")
@api_roles_required(*_READ_ROLES)
def list_sector_personnel(sector_id: int):
    """Personal activo de un sector. Jefe: solo su sector_id."""
    page_args, err = _parse_page_args()
    if err:
        return err
    page, per_page = page_args

    sort, err = _parse_sort()
    if err:
        return err
    sort_by, sort_dir = sort

    # `fecha` opcional (enunciado); sin asignaciones temporales, solo se valida formato.
    fecha_raw = request.args.get("fecha")
    if fecha_raw:
        try:
            date.fromisoformat(fecha_raw)
        except ValueError:
            return _error(
                "validation_error",
                "Parámetro fecha inválido.",
                fields={"fecha": ["Usá el formato YYYY-MM-DD."]},
            )

    try:
        items, total = PersonnelService.list_by_sector_for_actor(
            g.api_user,
            sector_id,
            page=page,
            per_page=per_page,
            sort_by=sort_by,
            sort_dir=sort_dir,
        )
    except SectorNotFoundError:
        return _error("not_found", "El sector no existe.", status=404)
    except PersonnelForbiddenError:
        return _error(
            "forbidden",
            "No tenés permisos para ver el personal de este sector.",
            status=403,
        )

    return _paginated_response(items, total, page, per_page)
