"""API de personal (enunciado §9).

GET    /api/personnel
POST   /api/personnel
GET    /api/personnel/<person_id>
PUT    /api/personnel/<person_id>
DELETE /api/personnel/<person_id>
GET    /api/sectors/<sector_id>/personnel
"""

from __future__ import annotations

from flask import Blueprint, g, jsonify, request, url_for
from pydantic import ValidationError

from core.models.personnel import Personnel
from core.services.personnel_service import (
    PersonnelForbiddenError,
    PersonnelNotFoundError,
    PersonnelService,
    PersonnelValidationError,
)
from core.services.sector_service import SectorNotFoundError
from core.validators.personnel_validator import PersonnelFormDTO
from web.helpers.api_pagination import clip_per_page, paginated_json, parse_page_args
from web.helpers.jwt_auth import api_permission_required

personnel_api_bp = Blueprint("api_personnel", __name__, url_prefix="/api/personnel")
sector_personnel_api_bp = Blueprint("api_sector_personnel", __name__, url_prefix="/api/sectors")

_SORT_FIELDS = frozenset({"name", "dni", "created_at"})
_ESTADOS = frozenset({"activo", "inactivo", "todos"})


def _error(code: str, message: str, status: int = 400, fields: dict | None = None):
    """Respuesta de error JSON uniforme de la API de personal."""
    payload = {"error": {"code": code, "message": message}}
    if fields is not None:
        payload["error"]["fields"] = fields
    return jsonify(payload), status


def _parse_int(value: str | None) -> int | None:
    """Parsea un entero de query; vacío → None; inválido → ValueError."""
    if not value or not value.strip():
        return None
    return int(value.strip())


def _validation_error(error: ValidationError):
    """Traduce ValidationError de Pydantic a 422 con fields."""
    fields = {}
    for item in error.errors(include_context=False, include_input=False):
        campo = str(item["loc"][0]) if item["loc"] else "body"
        fields.setdefault(campo, []).append(item.get("type") or item.get("msg", "Campo inválido"))
    return _error("validation_error", "Datos de entrada inválidos.", 422, fields)


def _business_error(error: PersonnelValidationError):
    """Traduce error de negocio de personal a 409/422."""
    if error.errors.get("dni") == "dni_taken":
        return _error(
            "dni_taken",
            "Ya existe una persona con ese DNI.",
            409,
            {"dni": ["dni_taken"]},
        )
    return _error(
        "validation_error",
        "Datos de entrada inválidos.",
        422,
        {k: [v] for k, v in error.errors.items()},
    )


def _person_dict(person: Personnel) -> dict:
    """Serializa una persona al dict del contrato API."""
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
        "sector": (
            {"id": person.sector.id, "name": person.sector.name}
            if person.sector
            else ({"id": person.sector_id, "name": None} if person.sector_id else None)
        ),
        "menu_type": (
            {"id": menu.id, "name": menu.name}
            if menu
            else ({"id": person.menu_type_id, "name": None} if person.menu_type_id else None)
        ),
        "created_at": person.created_at.isoformat() if person.created_at else None,
        "updated_at": person.updated_at.isoformat() if person.updated_at else None,
    }


@personnel_api_bp.get("")
@personnel_api_bp.get("/")
@api_permission_required("personnel_show")
def list_personnel():
    """Buscar y listar personal con scoping automático por rol."""
    try:
        sector_id = _parse_int(request.args.get("sector_id"))
        personnel_type_id = _parse_int(request.args.get("personnel_type_id"))
        page = max(1, _parse_int(request.args.get("page")) or 1)
        per_page = clip_per_page(_parse_int(request.args.get("per_page")))
    except ValueError:
        return _error("bad_request", "Parámetros de filtro o paginación inválidos.", 400)

    estado = (request.args.get("estado") or "activo").strip().lower()
    if estado not in _ESTADOS:
        return _error("bad_request", "Parámetro 'estado' inválido.", 400)
    is_active = True if estado == "activo" else (False if estado == "inactivo" else None)

    sort_by = (request.args.get("sort_by") or "name").strip().lower()
    sort_by = sort_by if sort_by in _SORT_FIELDS else "name"
    sort_dir = (
        "desc" if (request.args.get("sort_dir") or "asc").strip().lower() == "desc" else "asc"
    )

    try:
        items, total = PersonnelService.list_for_actor(
            g.api_user,
            dni=(request.args.get("dni") or "").strip() or None,
            name=(request.args.get("name") or "").strip() or None,
            sector_id=sector_id,
            personnel_type_id=personnel_type_id,
            is_active=is_active,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            per_page=per_page,
        )
        return paginated_json([_person_dict(p) for p in items], total, page, per_page)
    except PersonnelForbiddenError:
        return _error("forbidden", "No tenés permisos para esta operación.", 403)
    except PersonnelValidationError as error:
        return _business_error(error)


@personnel_api_bp.get("/<int:person_id>")
@api_permission_required("personnel_show")
def get_personnel(person_id: int):
    """Devuelve una persona por ID."""
    try:
        person = PersonnelService.get_for_actor(g.api_user, person_id)
        return jsonify(_person_dict(person)), 200
    except PersonnelNotFoundError:
        return _error("not_found", "La persona no existe.", 404)
    except PersonnelForbiddenError:
        return _error("forbidden", "No tenés permisos para ver esta persona.", 403)


@personnel_api_bp.post("")
@personnel_api_bp.post("/")
@api_permission_required("personnel_new")
def create_personnel():
    """Crea una persona a partir del JSON recibido."""
    payload = request.get_json(silent=True)
    if payload is None:
        return _error("invalid_json", "Se esperaba un cuerpo JSON con los datos de la persona.")
    if not isinstance(payload, dict):
        return _error("validation_error", "Datos de entrada inválidos.", 422)
    payload.setdefault("is_active", True)

    try:
        dto = PersonnelFormDTO(**payload)
        person = PersonnelService.create_for_actor(g.api_user, dto)
        return (
            jsonify(_person_dict(person)),
            201,
            {
                "Location": url_for("api_personnel.get_personnel", person_id=person.id),
            },
        )
    except ValidationError as error:
        return _validation_error(error)
    except PersonnelForbiddenError:
        return _error("forbidden", "No tenés permisos para crear esta persona.", 403)
    except PersonnelValidationError as error:
        return _business_error(error)


@personnel_api_bp.put("/<int:person_id>")
@api_permission_required("personnel_update")
def update_personnel(person_id: int):
    """Actualiza una persona existente."""
    try:
        # Mismo alcance que GET: el Jefe no distingue existencia fuera de su vista.
        existing = PersonnelService.get_for_actor(g.api_user, person_id)
    except PersonnelNotFoundError:
        return _error("not_found", "La persona no existe.", 404)
    except PersonnelForbiddenError:
        return _error("forbidden", "No tenés permisos para modificar esta persona.", 403)

    payload = request.get_json(silent=True)
    if payload is None:
        return _error("invalid_json", "Se esperaba un cuerpo JSON con los datos de la persona.")
    if not isinstance(payload, dict):
        return _error("validation_error", "Datos de entrada inválidos.", 422)
    payload.setdefault("is_active", existing.is_active)

    try:
        dto = PersonnelFormDTO(**payload)
        person = PersonnelService.update_for_actor(g.api_user, person_id, dto)
        return jsonify(_person_dict(person)), 200
    except ValidationError as error:
        return _validation_error(error)
    except PersonnelForbiddenError:
        return _error("forbidden", "No tenés permisos para modificar esta persona.", 403)
    except PersonnelValidationError as error:
        return _business_error(error)


@personnel_api_bp.delete("/<int:person_id>")
@api_permission_required("personnel_destroy")
def delete_personnel(person_id: int):
    """Elimina una persona, o la desactiva si tiene historial."""
    try:
        PersonnelService.destroy_for_actor(g.api_user, person_id)
        return "", 204
    except PersonnelNotFoundError:
        return _error("not_found", "La persona no existe.", 404)
    except PersonnelForbiddenError:
        return _error("forbidden", "No tenés permisos para eliminar esta persona.", 403)


@sector_personnel_api_bp.get("/<int:sector_id>/personnel")
@api_permission_required("personnel_show")
def list_sector_personnel(sector_id: int):
    """Personal activo de un sector (Jefe: solo su propio sector_id)."""
    page, per_page = parse_page_args()

    try:
        items, total = PersonnelService.list_by_sector_for_actor(
            g.api_user,
            sector_id,
            page=page,
            per_page=per_page,
            sort_by=(
                (request.args.get("sort_by") or "name").strip().lower()
                if request.args.get("sort_by") in _SORT_FIELDS
                else "name"
            ),
            sort_dir=(
                "desc"
                if (request.args.get("sort_dir") or "asc").strip().lower() == "desc"
                else "asc"
            ),
        )
        return paginated_json([_person_dict(p) for p in items], total, page, per_page)
    except SectorNotFoundError:
        return _error("not_found", "El sector no existe.", 404)
    except PersonnelForbiddenError:
        return _error("forbidden", "No tenés permisos para ver el personal de este sector.", 403)
