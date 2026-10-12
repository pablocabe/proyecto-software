from typing import Any

from pydantic import ValidationError

from core.utils.csv import generate_csv_bytes, read_csv

from core.constants.personnel_types import (
    PERSONNEL_TYPE_PERSONAL_FIJO,
    PERSONNEL_TYPE_RESIDENTE,
)
from core.constants.roles import (
    ROLE_JEFE_DE_SERVICIO,
    ROLE_SECTOR_COMEDOR,
    ROLE_SERVICIO_ALIMENTACION,
)
from core.models.personnel import Personnel
from core.models.user import User
from core.repositories.personnel_repository import PersonnelRepository
from core.services.menu_type_service import MenuTypeService
from core.services.personnel_type_service import PersonnelTypeService
from core.services.role_service import RoleService
from core.services.sector_service import SectorService
from core.validators.personnel_validator import PersonnelFormDTO


class PersonnelValidationError(Exception):
    """Errores de negocio/capa 2. `errors` es campo -> código en inglés."""

    def __init__(self, errors: dict[str, str]) -> None:
        self.errors = errors
        super().__init__(errors)


class PersonnelNotFoundError(Exception):
    """La persona solicitada no existe."""


class PersonnelForbiddenError(Exception):
    """El actor autenticado no puede operar sobre este personal."""


class PersonnelService:
    """Lógica de negocio de la entidad Personnel."""

    @staticmethod
    def get(person_id: int) -> Personnel:
        person = PersonnelRepository.get_by_id(person_id)
        if person is None:
            raise PersonnelNotFoundError()
        return person

    @staticmethod
    def find_by_dni(dni: str) -> Personnel | None:
        return PersonnelRepository.get_by_dni(dni)

    @staticmethod
    def get_by_ids(personnel_ids: set[int]) -> list[Personnel]:
        return PersonnelRepository.get_by_ids(personnel_ids)

    @staticmethod
    def is_resident(person: Personnel) -> bool:
        ptype = person.personnel_type or PersonnelTypeService.get(
            person.personnel_type_id
        )
        return ptype is not None and ptype.name == PERSONNEL_TYPE_RESIDENTE

    @staticmethod
    def _role_name(user: User) -> str | None:
        role = RoleService.get(user.role_id)
        return role.name if role else None

    @staticmethod
    def actor_can_view(actor: User, person: Personnel) -> bool:
        role_name = PersonnelService._role_name(actor)
        if role_name in (ROLE_SERVICIO_ALIMENTACION, ROLE_SECTOR_COMEDOR):
            return True
        if role_name != ROLE_JEFE_DE_SERVICIO:
            return False
        if actor.sector_id is None:
            return False
        if person.sector_id == actor.sector_id:
            return True
        return PersonnelService.is_resident(person)

    @staticmethod
    def actor_can_mutate(actor: User, person: Personnel) -> bool:
        """Escritura: Alimentación todo; Jefe solo Personal Fijo de su sector."""
        role_name = PersonnelService._role_name(actor)
        if role_name == ROLE_SERVICIO_ALIMENTACION:
            return True
        if role_name != ROLE_JEFE_DE_SERVICIO:
            return False
        if actor.sector_id is None:
            return False
        if PersonnelService.is_resident(person):
            return False
        return person.sector_id == actor.sector_id

    @staticmethod
    def get_for_actor(actor: User, person_id: int) -> Personnel:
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
        role_name = PersonnelService._role_name(actor)
        sector_or_resident_type = None
        effective_sector_id = sector_id

        if role_name == ROLE_JEFE_DE_SERVICIO:
            if actor.sector_id is None:
                raise PersonnelForbiddenError()
            # No confiar en sector_id del cliente: forzar alcance del jefe.
            effective_sector_id = None
            residente = PersonnelTypeService.get_by_name(PERSONNEL_TYPE_RESIDENTE)
            if residente is None:
                raise PersonnelValidationError(
                    {"personnel_type_id": "personnel_type_not_found"}
                )
            sector_or_resident_type = (actor.sector_id, residente.id)
        elif role_name not in (ROLE_SERVICIO_ALIMENTACION, ROLE_SECTOR_COMEDOR):
            raise PersonnelForbiddenError()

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
        """Personal activo de un sector (nested). Jefe solo su propio sector."""
        role_name = PersonnelService._role_name(actor)
        if role_name == ROLE_JEFE_DE_SERVICIO:
            if actor.sector_id is None or actor.sector_id != sector_id:
                raise PersonnelForbiddenError()
        elif role_name not in (ROLE_SERVICIO_ALIMENTACION, ROLE_SECTOR_COMEDOR):
            raise PersonnelForbiddenError()

        SectorService.get(sector_id)  # 404 si no existe

        return PersonnelRepository.list_paginated(
            sector_id=sector_id,
            is_active=True,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            per_page=per_page,
        )

    @staticmethod
    def create_for_actor(actor: User, dto: PersonnelFormDTO) -> Personnel:
        role_name = PersonnelService._role_name(actor)
        if role_name == ROLE_JEFE_DE_SERVICIO:
            if actor.sector_id is None:
                raise PersonnelForbiddenError()
            ptype = PersonnelTypeService.get(dto.personnel_type_id)
            if ptype is None:
                raise PersonnelValidationError(
                    {"personnel_type_id": "personnel_type_not_found"}
                )
            if ptype.name == PERSONNEL_TYPE_RESIDENTE:
                raise PersonnelForbiddenError()
            if ptype.name != PERSONNEL_TYPE_PERSONAL_FIJO:
                raise PersonnelForbiddenError()
            # Sector desde el token; ignorar body.
            dto = dto.model_copy(update={"sector_id": actor.sector_id})
        elif role_name != ROLE_SERVICIO_ALIMENTACION:
            raise PersonnelForbiddenError()

        return PersonnelService.create(dto)

    @staticmethod
    def update_for_actor(
        actor: User, person_id: int, dto: PersonnelFormDTO
    ) -> Personnel:
        person = PersonnelService.get(person_id)
        if not PersonnelService.actor_can_mutate(actor, person):
            raise PersonnelForbiddenError()

        role_name = PersonnelService._role_name(actor)
        if role_name == ROLE_JEFE_DE_SERVICIO:
            ptype = PersonnelTypeService.get(dto.personnel_type_id)
            if ptype is None:
                raise PersonnelValidationError(
                    {"personnel_type_id": "personnel_type_not_found"}
                )
            if ptype.name != PERSONNEL_TYPE_PERSONAL_FIJO:
                raise PersonnelForbiddenError()
            # No trasladar de sector ni convertir a Residente.
            dto = dto.model_copy(update={"sector_id": actor.sector_id})

        return PersonnelService.update(person_id, dto)

    @staticmethod
    def destroy_for_actor(actor: User, person_id: int) -> str:
        person = PersonnelService.get(person_id)
        if not PersonnelService.actor_can_mutate(actor, person):
            raise PersonnelForbiddenError()
        return PersonnelService.destroy(person_id)

    @staticmethod
    def sync_user_as_personnel(user) -> None:
        """Crea o vincula un registro de Personal para un Jefe de Servicio."""
        from core.constants.menu_types import MENU_TYPE_GENERAL

        role = RoleService.get(user.role_id)
        if not role or role.name != ROLE_JEFE_DE_SERVICIO:
            return

        person = PersonnelRepository.get_by_dni(user.dni)
        if person:
            # Si ya existe, actualizamos su user_id y lo asociamos al sector del jefe
            if person.user_id is None:
                person.user_id = user.id
            if person.sector_id != user.sector_id:
                person.sector_id = user.sector_id
            PersonnelRepository.save(person)
        else:
            # Si no existe, lo creamos como Personal Fijo
            fijo_type = PersonnelTypeService.get_by_name(PERSONNEL_TYPE_PERSONAL_FIJO)
            general_menu = MenuTypeService.get_by_name(MENU_TYPE_GENERAL)

            if fijo_type:
                new_person = Personnel(
                    first_name=user.first_name,
                    last_name=user.last_name,
                    dni=user.dni,
                    is_active=user.is_active,
                    personnel_type_id=fijo_type.id,
                    sector_id=user.sector_id,
                    menu_type_id=general_menu.id if general_menu else None,
                    user_id=user.id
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
        errors = PersonnelService._validate_references(dto)
        if errors:
            raise PersonnelValidationError(errors)

        sector_id = PersonnelService._resolve_sector(
            dto.personnel_type_id, dto.sector_id
        )

        person = Personnel(
            first_name=dto.first_name,
            last_name=dto.last_name,
            dni=dto.dni,
            is_active=dto.is_active,
            personnel_type_id=dto.personnel_type_id,
            sector_id=sector_id,
            menu_type_id=dto.menu_type_id,
        )
        return PersonnelRepository.save(person)

    @staticmethod
    def update(person_id: int, dto: PersonnelFormDTO) -> Personnel:
        person = PersonnelRepository.get_by_id(person_id)
        if person is None:
            raise PersonnelNotFoundError()

        errors = PersonnelService._validate_references(dto, person_id=person_id)
        if errors:
            raise PersonnelValidationError(errors)

        sector_id = PersonnelService._resolve_sector(
            dto.personnel_type_id, dto.sector_id
        )

        person.first_name = dto.first_name
        person.last_name = dto.last_name
        person.dni = dto.dni
        # El estado solo se modifica mediante la acción específica de activar/desactivar
        person.personnel_type_id = dto.personnel_type_id
        person.sector_id = sector_id
        person.menu_type_id = dto.menu_type_id

        return PersonnelRepository.save(person)

    @staticmethod
    def toggle_active(person_id: int) -> bool:
        """Activa o desactiva a una persona (soft-delete). Devuelve el nuevo estado is_active."""
        person = PersonnelRepository.get_by_id(person_id)
        if person is None:
            raise PersonnelNotFoundError()

        person.is_active = not person.is_active
        PersonnelRepository.save(person)
        return person.is_active

    @staticmethod
    def destroy(person_id: int) -> str:
        """Desactiva a la persona (elimina borrado físico según reglas de dominio)."""
        person = PersonnelRepository.get_by_id(person_id)
        if person is None:
            raise PersonnelNotFoundError()

        person.is_active = False
        PersonnelRepository.save(person)
        return "deactivated"

    @staticmethod
    def import_from_csv(stream: Any) -> dict[str, Any]:
        """Procesa e importa personal desde un archivo CSV utilizando core.utils.csv."""
        rows = read_csv(stream)

        personnel_types = {
            pt.name.lower(): pt.id for pt in PersonnelTypeService.list_all()
        }
        menu_types = {mt.name.lower(): mt.id for mt in MenuTypeService.list_all()}
        sectors = {s.name.lower(): s.id for s in SectorService.list_active()}

        results = {
            "total_processed": 0,
            "imported_count": 0,
            "rejected_count": 0,
            "errors": [],
        }

        for row_number, row in rows:
            results["total_processed"] += 1
            dni = (row.get("dni") or "").strip()
            first_name = (row.get("first_name") or row.get("nombre") or "").strip()
            last_name = (row.get("last_name") or row.get("apellido") or "").strip()
            pt_name = (
                row.get("personnel_type") or row.get("tipo_personal") or ""
            ).strip().lower()
            sector_name = (row.get("sector") or "").strip().lower()
            mt_name = (
                row.get("menu_type") or row.get("menu") or row.get("tipo_menu") or ""
            ).strip().lower()

            pt_id = personnel_types.get(pt_name)
            mt_id = menu_types.get(mt_name)
            sec_id = sectors.get(sector_name) if sector_name else None

            raw_dict = {
                "first_name": first_name,
                "last_name": last_name,
                "dni": dni,
                "personnel_type_id": pt_id or 0,
                "sector_id": sec_id,
                "menu_type_id": mt_id or 0,
                "is_active": True,
            }

            try:
                dto = PersonnelFormDTO(**raw_dict)
                PersonnelService.create(dto)
                results["imported_count"] += 1
            except ValidationError as err:
                msg = ", ".join(f"{e['loc'][0]}: {e['msg']}" for e in err.errors())
                results["rejected_count"] += 1
                results["errors"].append(f"Fila {row_number} (DNI {dni}): {msg}")
            except PersonnelValidationError as err:
                msg = ", ".join(f"{k}: {v}" for k, v in err.errors.items())
                results["rejected_count"] += 1
                results["errors"].append(f"Fila {row_number} (DNI {dni}): {msg}")
            except Exception as e:
                results["rejected_count"] += 1
                results["errors"].append(f"Fila {row_number} (DNI {dni}): {str(e)}")

        return results

    @staticmethod
    def export_to_csv() -> bytes:
        """Exporta todo el personal a bytes de archivo CSV."""
        personnel_list = PersonnelRepository.list_all()
        fieldnames = [
            "dni",
            "first_name",
            "last_name",
            "personnel_type",
            "sector",
            "menu_type",
            "is_active",
        ]
        data_rows = []
        for p in personnel_list:
            data_rows.append(
                {
                    "dni": p.dni,
                    "first_name": p.first_name,
                    "last_name": p.last_name,
                    "personnel_type": p.personnel_type.name if p.personnel_type else "",
                    "sector": p.sector.name if p.sector else "Sin sector",
                    "menu_type": p.menu_type.name if p.menu_type else "General",
                    "is_active": "Activo" if p.is_active else "Inactivo",
                }
            )
        return generate_csv_bytes(fieldnames, data_rows)


    @staticmethod
    def _validate_references(
        data: PersonnelFormDTO,
        *,
        person_id: int | None = None,
    ) -> dict[str, str]:
        """Reglas de negocio que consultan la base de datos."""
        errors: dict[str, str] = {}

        # 1. Unicidad de DNI
        existing = PersonnelRepository.get_by_dni(data.dni)
        if existing is not None and existing.id != person_id:
            errors["dni"] = "dni_taken"

        # 2. Existencia de Tipo de Personal
        pt = PersonnelTypeService.get(data.personnel_type_id)
        if pt is None:
            errors["personnel_type_id"] = "personnel_type_not_found"
            return errors

        # 3. Reglas de Sector según Tipo de Personal
        if pt.name == PERSONNEL_TYPE_PERSONAL_FIJO:
            # Personal Fijo: sector obligatorio
            if data.sector_id is None:
                errors["sector_id"] = "sector_required"
            else:
                sector = SectorService.find_by_id(data.sector_id)
                if sector is None:
                    errors["sector_id"] = "sector_not_found"
                elif not sector.is_active:
                    errors["sector_id"] = "sector_inactive"
        # Residente: sin sector (se limpia en _resolve_sector); no validar sector_id del body.

        # 4. Existencia de Tipo de Menú
        mt = MenuTypeService.get(data.menu_type_id)
        if mt is None:
            errors["menu_type_id"] = "menu_type_not_found"

        return errors

    @staticmethod
    def _resolve_sector(personnel_type_id: int, sector_id: int | None) -> int | None:
        """Personal Fijo conserva sector; Residente siempre queda sin sector."""
        pt = PersonnelTypeService.get(personnel_type_id)
        if pt is not None and pt.name == PERSONNEL_TYPE_RESIDENTE:
            return None
        return sector_id
