"""Servicio de lógica de negocio de personal. Sin Flask."""

from typing import Any
from pydantic import ValidationError

from core.database import db
from core.utils.csv import PERSONNEL_CSV_COLUMNS, generate_csv_bytes, parse_csv
from core.constants.personnel_types import (
    PERSONNEL_TYPE_PERSONAL_FIJO,
    PERSONNEL_TYPE_RESIDENTE,
)
from core.constants.roles import ROLE_JEFE_DE_SERVICIO
from core.constants.menu_types import MENU_TYPE_GENERAL
from core.exceptions.personnel import (
    PersonnelForbiddenError,
    PersonnelNotFoundError,
    PersonnelValidationError,
)
from core.models.personnel import Personnel
from core.models.user import User
from core.repositories.personnel_repository import PersonnelRepository
from core.services.menu_type_service import MenuTypeService
from core.services.personnel_type_service import PersonnelTypeService
from core.services.role_service import RoleService
from core.services.sector_service import SectorService
from core.validators.personnel_validator import PersonnelFormDTO


class PersonnelService:
    """Lógica de negocio de la entidad Personnel."""

    @staticmethod
    def get(person_id: int) -> Personnel:
        """Persona por id; falla si no existe."""
        person = PersonnelRepository.get_by_id(person_id)
        if person is None:
            raise PersonnelNotFoundError()
        return person

    @staticmethod
    def get_by_ids(personnel_ids: set[int]) -> list[Personnel]:
        """Lista las personas cuyos ids están en el conjunto."""
        return PersonnelRepository.get_by_ids(personnel_ids)

    @staticmethod
    def find_by_dni(dni: str) -> Personnel | None:
        """Obtiene una persona por DNI a través de su repositorio."""
        return PersonnelRepository.get_by_dni(dni)

    @staticmethod
    def list_active_residents() -> list[Personnel]:
        """Lista todos los residentes activos ordenados por apellido y nombre."""
        residente = PersonnelTypeService.get_by_name(PERSONNEL_TYPE_RESIDENTE)
        if not residente:
            return []
        return PersonnelRepository.list_active_by_type_id(residente.id)

    @staticmethod
    def is_resident(person: Personnel) -> bool:
        """True si la persona es de tipo Residente."""
        ptype = person.personnel_type or PersonnelTypeService.get(person.personnel_type_id)
        return ptype is not None and ptype.name == PERSONNEL_TYPE_RESIDENTE

    @staticmethod
    def _role_name(user: User) -> str | None:
        """Nombre del rol del usuario, o None si no hay rol."""
        role = RoleService.get(user.role_id)
        return role.name if role else None

    @staticmethod
    def actor_can_view(actor: User, person: Personnel) -> bool:
        """Alcance de lectura. El permiso de entrar ya lo resolvió el decorator.

        El jefe ve su sector y los residentes. El resto ve a cualquiera.
        """
        if PersonnelService._role_name(actor) != ROLE_JEFE_DE_SERVICIO:
            return True
        if not actor.sector_id:
            return False
        return person.sector_id == actor.sector_id or PersonnelService.is_resident(person)

    @staticmethod
    def actor_can_mutate(actor: User, person: Personnel) -> bool:
        """Alcance de escritura. El jefe solo toca Personal fijo de su sector."""
        if PersonnelService._role_name(actor) != ROLE_JEFE_DE_SERVICIO:
            return True
        if not actor.sector_id:
            return False
        return not PersonnelService.is_resident(person) and person.sector_id == actor.sector_id

    @staticmethod
    def get_for_actor(actor: User, person_id: int) -> Personnel:
        """Persona por id, validando que el actor pueda verla."""
        person = PersonnelService.get(person_id)
        if not PersonnelService.actor_can_view(actor, person):
            raise PersonnelForbiddenError()
        return person

    @staticmethod
    def list_for_actor(
        actor: User,
        *,
        dni: str | None = None,
        name: str | None = None,
        sector_id: int | None = None,
        personnel_type_id: int | None = None,
        is_active: bool | None = True,
        sort_by: str = "name",
        sort_dir: str = "asc",
        page: int = 1,
        per_page: int = 25,
    ) -> tuple[list[Personnel], int]:
        """Listado API con scoping del Jefe (su sector + Residentes)."""
        role = PersonnelService._role_name(actor)
        sector_or_resident_type = None
        effective_sector_id = sector_id

        if role == ROLE_JEFE_DE_SERVICIO:
            if not actor.sector_id:
                raise PersonnelForbiddenError()
            effective_sector_id = None
            residente = PersonnelTypeService.get_by_name(PERSONNEL_TYPE_RESIDENTE)
            if not residente:
                raise PersonnelValidationError({"personnel_type_id": "personnel_type_not_found"})
            sector_or_resident_type = (actor.sector_id, residente.id)

        return PersonnelRepository.list_paginated(
            dni=dni,
            name=name,
            sector_id=effective_sector_id,
            personnel_type_id=personnel_type_id,
            is_active=is_active,
            sector_or_resident_type=sector_or_resident_type,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            per_page=per_page,
        )

    @staticmethod
    def list_by_sector_for_actor(
        actor: User,
        sector_id: int,
        *,
        page: int = 1,
        per_page: int = 25,
        sort_by: str = "name",
        sort_dir: str = "asc",
    ) -> tuple[list[Personnel], int]:
        """Lista el personal activo de un sector. El jefe solo el propio."""
        role = PersonnelService._role_name(actor)
        if role == ROLE_JEFE_DE_SERVICIO and actor.sector_id != sector_id:
            raise PersonnelForbiddenError()

        SectorService.get(sector_id)
        return PersonnelRepository.list_paginated(
            sector_id=sector_id,
            is_active=True,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            per_page=per_page,
        )

    @staticmethod
    def _validate_actor_mutation(actor: User, dto: PersonnelFormDTO) -> PersonnelFormDTO:
        """Ajusta el DTO al alcance del actor (jefe solo Personal Fijo de su sector)."""
        role = PersonnelService._role_name(actor)
        if role == ROLE_JEFE_DE_SERVICIO:
            if not actor.sector_id:
                raise PersonnelForbiddenError()
            ptype = PersonnelTypeService.get(dto.personnel_type_id)
            if not ptype:
                raise PersonnelValidationError({"personnel_type_id": "personnel_type_not_found"})
            if ptype.name != PERSONNEL_TYPE_PERSONAL_FIJO:
                raise PersonnelForbiddenError()
            return dto.model_copy(update={"sector_id": actor.sector_id})
        return dto

    @staticmethod
    def create_for_actor(actor: User, dto: PersonnelFormDTO) -> Personnel:
        """Crea una persona aplicando las reglas de permisos del actor."""
        dto = PersonnelService._validate_actor_mutation(actor, dto)
        return PersonnelService.create(dto)

    @staticmethod
    def update_for_actor(actor: User, person_id: int, dto: PersonnelFormDTO) -> Personnel:
        """Actualiza una persona aplicando las reglas de permisos del actor."""
        person = PersonnelService.get(person_id)
        if not PersonnelService.actor_can_mutate(actor, person):
            raise PersonnelForbiddenError()
        dto = PersonnelService._validate_actor_mutation(actor, dto)
        return PersonnelService.update(person_id, dto)

    @staticmethod
    def destroy_for_actor(actor: User, person_id: int) -> str:
        """Elimina o desactiva una persona aplicando las reglas de permisos del actor."""
        person = PersonnelService.get(person_id)
        if not PersonnelService.actor_can_mutate(actor, person):
            raise PersonnelForbiddenError()
        return PersonnelService.destroy(person_id)

    @staticmethod
    def sync_user_as_personnel(user: User) -> None:
        """Espeja al Jefe de Servicio en Personal Fijo.

        Solo crea la ficha cuando el jefe ya tiene sector (se asigna desde
        Sectores). Si el personal ya existe, actualiza vínculo y sector
        (incluido None al liberarlo del sector).
        """
        role = RoleService.get(user.role_id)
        if not role or role.name != ROLE_JEFE_DE_SERVICIO:
            return

        # 1. Buscar primero por user_id (vínculo 1 a 1 ya establecido)
        person = PersonnelRepository.get_by_user_id(user.id)
        if person is None:
            # 2. Si no tiene ficha vinculada, buscar por DNI
            person = PersonnelRepository.get_by_dni(user.dni)

        if person:
            if person.user_id is None:
                # Comprobar que ningún otro personal tenga este user_id
                conflict_user = PersonnelRepository.get_by_user_id(user.id)
                if conflict_user is None:
                    person.user_id = user.id
            if person.sector_id != user.sector_id:
                person.sector_id = user.sector_id
            if person.dni != user.dni:
                conflict_dni = PersonnelRepository.get_by_dni(user.dni)
                if conflict_dni is None or conflict_dni.id == person.id:
                    person.dni = user.dni
            PersonnelRepository.save(person)
            return

        # No crear Personal Fijo sin sector: el alta del jefe llega sin sector.
        if user.sector_id is None:
            return

        fijo_type = PersonnelTypeService.get_by_name(PERSONNEL_TYPE_PERSONAL_FIJO)
        general_menu = MenuTypeService.get_by_name(MENU_TYPE_GENERAL)
        if not fijo_type:
            return

        # Evitar violación de unicidad de DNI o user_id antes de guardar
        if PersonnelRepository.get_by_dni(user.dni) is not None:
            return
        if PersonnelRepository.get_by_user_id(user.id) is not None:
            return

        new_person = Personnel(
            first_name=user.first_name,
            last_name=user.last_name,
            dni=user.dni,
            is_active=user.is_active,
            personnel_type_id=fijo_type.id,
            sector_id=user.sector_id,
            menu_type_id=general_menu.id if general_menu else None,
            user_id=user.id,
        )
        PersonnelRepository.save(new_person)

    @staticmethod
    def list(
        *,
        dni: str | None = None,
        name: str | None = None,
        sector_id: int | None = None,
        personnel_type_id: int | None = None,
        is_active: bool | None = None,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
        page: int = 1,
        per_page: int = 25,
    ) -> tuple[list[Personnel], int]:
        """Lista personal paginado con filtros y orden."""
        return PersonnelRepository.list_paginated(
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

    @staticmethod
    def create(dto: PersonnelFormDTO) -> Personnel:
        """Crea una persona validando reglas de negocio."""
        person = PersonnelService._build_person(dto)
        return PersonnelRepository.save(person)

    @staticmethod
    def _build_person(dto: PersonnelFormDTO) -> Personnel:
        """Valida referencias y arma la entidad sin persistir."""
        errors = PersonnelService._validate_references(dto)
        if errors:
            raise PersonnelValidationError(errors)
        sector_id = PersonnelService._resolve_sector(dto.personnel_type_id, dto.sector_id)
        return Personnel(
            first_name=dto.first_name,
            last_name=dto.last_name,
            dni=dto.dni,
            is_active=dto.is_active,
            personnel_type_id=dto.personnel_type_id,
            sector_id=sector_id,
            menu_type_id=dto.menu_type_id,
        )

    @staticmethod
    def _create_in_session(dto: PersonnelFormDTO) -> Personnel:
        """Valida y hace flush sin commit (para importación por lote)."""
        person = PersonnelService._build_person(dto)
        return PersonnelRepository.save_with_flush(person)

    @staticmethod
    def update(person_id: int, dto: PersonnelFormDTO) -> Personnel:
        """Actualiza una persona validando reglas de negocio."""
        person = PersonnelService.get(person_id)
        errors = PersonnelService._validate_references(dto, person_id=person_id)
        if errors:
            raise PersonnelValidationError(errors)

        person.first_name = dto.first_name
        person.last_name = dto.last_name
        person.dni = dto.dni
        person.personnel_type_id = dto.personnel_type_id
        person.sector_id = PersonnelService._resolve_sector(dto.personnel_type_id, dto.sector_id)
        person.menu_type_id = dto.menu_type_id
        return PersonnelRepository.save(person)

    @staticmethod
    def toggle_active(person_id: int) -> bool:
        """Alterna el estado activo y devuelve el nuevo valor."""
        person = PersonnelService.get(person_id)
        person.is_active = not person.is_active
        PersonnelRepository.save(person)
        return person.is_active

    @staticmethod
    def sector_has_personnel(sector_id: int) -> bool:
        """True si hay personal asignado a ese sector."""
        return PersonnelRepository.exists_for_sector(sector_id)

    @staticmethod
    def destroy(person_id: int) -> str:
        """Elimina físicamente si no tiene operaciones asociadas; si tiene historial, desactiva."""
        person = PersonnelRepository.get_by_id(person_id)
        if person is None:
            raise PersonnelNotFoundError()

        if PersonnelRepository.has_history(person_id):
            person.is_active = False
            PersonnelRepository.save(person)
            return "deactivated"

        PersonnelRepository.delete(person)
        return "deleted"

    @staticmethod
    def import_from_csv(stream: Any) -> dict[str, Any]:
        """Importa personal desde el CSV dni, first_name, last_name, personnel_type, sector,
        menu_type.

        Archivo vacío, sin filas o sin cabeceras obligatorias → PersonnelValidationError.
        Los errores por fila quedan en `errors` como dicts para traducir en la capa web.
        Las altas válidas se confirman en un solo commit al final del lote (savepoints
        por fila para no abortar el resto ante un error de persistencia).
        """
        headers, rows = parse_csv(stream)
        if not headers and not rows:
            raise PersonnelValidationError({"form": "csv_empty"})

        missing = [col for col in PERSONNEL_CSV_COLUMNS if col not in set(headers)]
        if missing:
            raise PersonnelValidationError(
                {"form": "csv_columns"},
                ctx={"columns": ", ".join(missing)},
            )

        if not rows:
            raise PersonnelValidationError({"form": "csv_no_rows"})

        personnel_types = {pt.name.lower(): pt.id for pt in PersonnelTypeService.list_all()}
        menu_types = {mt.name.lower(): mt.id for mt in MenuTypeService.list_all()}
        sectors = {s.name.lower(): s.id for s in SectorService.list_active()}

        results: dict[str, Any] = {
            "total_processed": 0,
            "imported_count": 0,
            "rejected_count": 0,
            "errors": [],
        }

        try:
            for row_number, row in rows:
                results["total_processed"] += 1
                dni = (row.get("dni") or "").strip()
                pt_name = (row.get("personnel_type") or "").strip().lower()
                sector_name = (row.get("sector") or "").strip().lower()
                mt_name = (row.get("menu_type") or "").strip().lower()

                try:
                    dto = PersonnelFormDTO(
                        dni=dni,
                        first_name=(row.get("first_name") or "").strip(),
                        last_name=(row.get("last_name") or "").strip(),
                        personnel_type_id=personnel_types.get(pt_name, 0),
                        sector_id=sectors.get(sector_name) if sector_name else None,
                        menu_type_id=menu_types.get(mt_name, 0),
                        is_active=True,
                    )
                    with db.session.begin_nested():
                        PersonnelService._create_in_session(dto)
                    results["imported_count"] += 1
                except PersonnelValidationError as exc:
                    results["rejected_count"] += 1
                    results["errors"].append(
                        {
                            "row": row_number,
                            "dni": dni or "—",
                            "kind": "business",
                            "errors": exc.errors,
                            "ctx": getattr(exc, "ctx", {}) or {},
                        }
                    )
                except ValidationError as exc:
                    results["rejected_count"] += 1
                    results["errors"].append(
                        {
                            "row": row_number,
                            "dni": dni or "—",
                            "kind": "pydantic",
                            "errors": exc.errors(
                                include_context=False,
                                include_input=False,
                            ),
                        }
                    )
                except Exception as exc:
                    results["rejected_count"] += 1
                    results["errors"].append(
                        {
                            "row": row_number,
                            "dni": dni or "—",
                            "kind": "other",
                            "message": str(exc),
                        }
                    )

            PersonnelRepository.commit()
        except Exception:
            PersonnelRepository.rollback()
            raise

        return results

    @staticmethod
    def export_to_csv() -> bytes:
        """Exporta el personal a CSV."""
        fieldnames = [
            "dni",
            "first_name",
            "last_name",
            "personnel_type",
            "sector",
            "menu_type",
            "is_active",
        ]
        data = [
            {
                "dni": p.dni,
                "first_name": p.first_name,
                "last_name": p.last_name,
                "personnel_type": p.personnel_type.name if p.personnel_type else "",
                "sector": p.sector.name if p.sector else "Sin sector",
                "menu_type": p.menu_type.name if p.menu_type else "General",
                "is_active": "Activo" if p.is_active else "Inactivo",
            }
            for p in PersonnelRepository.list_all()
        ]
        return generate_csv_bytes(fieldnames, data)

    @staticmethod
    def _validate_references(
        data: PersonnelFormDTO, *, person_id: int | None = None
    ) -> dict[str, str]:
        """Valida DNI único y referencias (tipo, sector, menú); mapa campo→código."""
        errors = {}

        dni_error = PersonnelService._dni_conflict(data, person_id=person_id)
        if dni_error:
            errors["dni"] = dni_error

        pt = PersonnelTypeService.get(data.personnel_type_id)
        if pt is None:
            errors["personnel_type_id"] = "personnel_type_not_found"
            return errors

        if pt.name == PERSONNEL_TYPE_PERSONAL_FIJO:
            if data.sector_id is None:
                errors["sector_id"] = "sector_required"
            else:
                sector = SectorService.find_by_id(data.sector_id)
                if not sector:
                    errors["sector_id"] = "sector_not_found"
                elif not sector.is_active:
                    errors["sector_id"] = "sector_inactive"

        if not MenuTypeService.get(data.menu_type_id):
            errors["menu_type_id"] = "menu_type_not_found"

        return errors

    @staticmethod
    def _dni_conflict(data: PersonnelFormDTO, *, person_id: int | None = None) -> str | None:
        """Código de conflicto si el DNI ya pertenece a otra persona del sistema.

        Mira las dos tablas: `personnel` y `users`. En la edición, la propia ficha
        (`person_id`) y el usuario vinculado a ella (`user_id`, el jefe espejado por
        `sync_user_as_personnel`) no cuentan como conflicto.
        """
        current = PersonnelRepository.get_by_id(person_id) if person_id is not None else None
        own_user_id = current.user_id if current is not None else None

        from core.services.user_service import UserService

        existing = PersonnelRepository.get_by_dni(data.dni)
        if existing is not None and existing.id != person_id:
            if existing.user_id is not None:
                linked = UserService.find_by_id(existing.user_id)
                return PersonnelService._jefe_conflict(linked, data.sector_id)
            return "dni_taken"

        user = UserService.find_by_dni(data.dni)
        if user is not None and user.id != own_user_id:
            return PersonnelService._jefe_conflict(user, data.sector_id)

        return None

    @staticmethod
    def _jefe_conflict(user: User | None, sector_id: int | None) -> str:
        """Si el DNI es de un jefe con sector, distingue este sector de otro."""
        if user is not None and user.sector_id is not None:
            role = RoleService.get(user.role_id)
            if role and role.name == ROLE_JEFE_DE_SERVICIO:
                if user.sector_id == sector_id:
                    return "jefe_same_sector"
                return "jefe_other_sector"
        return "dni_taken"

    @staticmethod
    def _resolve_sector(personnel_type_id: int, sector_id: int | None) -> int | None:
        """Los residentes no tienen sector; el resto conserva sector_id."""
        pt = PersonnelTypeService.get(personnel_type_id)
        return None if (pt and pt.name == PERSONNEL_TYPE_RESIDENTE) else sector_id
