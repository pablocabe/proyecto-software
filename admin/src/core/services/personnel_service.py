from typing import Any

from pydantic import ValidationError

from core.utils.csv import generate_csv_bytes, read_csv

from core.constants.personnel_types import (
    PERSONNEL_TYPE_PERSONAL_FIJO,
    PERSONNEL_TYPE_RESIDENTE,
)
from core.models.personnel import Personnel
from core.repositories.personnel_repository import PersonnelRepository
from core.services.menu_type_service import MenuTypeService
from core.services.personnel_type_service import PersonnelTypeService
from core.services.sector_service import SectorService
from core.validators.personnel_validator import PersonnelFormDTO


class PersonnelValidationError(Exception):
    """Errores de negocio/capa 2. `errors` es campo -> código en inglés."""

    def __init__(self, errors: dict[str, str]) -> None:
        self.errors = errors
        super().__init__(errors)


class PersonnelNotFoundError(Exception):
    """La persona solicitada no existe."""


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
    def sync_user_as_personnel(user) -> None:
        """Crea o vincula un registro de Personal para un Jefe de Servicio."""
        from core.constants.roles import ROLE_JEFE_DE_SERVICIO
        from core.services.role_service import RoleService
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
                sector = SectorService.get(data.sector_id)
                if sector is None:
                    errors["sector_id"] = "sector_not_found"
                elif not sector.is_active:
                    errors["sector_id"] = "sector_inactive"
        elif data.sector_id is not None:
            # Residente: sector opcional, pero si se elige debe ser válido y activo
            sector = SectorService.get(data.sector_id)
            if sector is None:
                errors["sector_id"] = "sector_not_found"
            elif not sector.is_active:
                errors["sector_id"] = "sector_inactive"

        # 4. Existencia de Tipo de Menú
        mt = MenuTypeService.get(data.menu_type_id)
        if mt is None:
            errors["menu_type_id"] = "menu_type_not_found"

        return errors

    @staticmethod
    def _resolve_sector(personnel_type_id: int, sector_id: int | None) -> int | None:
        """Devuelve el sector_id tal como fue elegido.

        Personal Fijo: sector obligatorio (validado antes de llegar acá).
        Residente: sector opcional — si lo eligió se respeta, si no queda None.
        """
        return sector_id
