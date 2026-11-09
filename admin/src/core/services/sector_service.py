"""Servicio de lógica de negocio de sectores. Sin Flask."""

from core.constants.roles import ROLE_JEFE_DE_SERVICIO
from core.exceptions.sector import SectorNotFoundError, SectorValidationError
from core.models.sector import Sector
from core.repositories.sector_repository import SectorRepository
from core.services.role_service import RoleService
from core.validators.sector_validator import SectorFormDTO


class SectorService:
    """Lógica de negocio de sectores. Sin Flask."""

    @staticmethod
    def get(sector_id: int) -> Sector:
        """Sector por id; falla si no existe."""
        sector = SectorRepository.get_by_id(sector_id)
        if sector is None:
            raise SectorNotFoundError()
        return sector

    @staticmethod
    def find_by_id(sector_id: int) -> Sector | None:
        """Devuelve el sector o None si no existe (usado para validaciones internas)."""
        return SectorRepository.get_by_id(sector_id)

    @staticmethod
    def find_by_name(name: str) -> Sector | None:
        """Devuelve el sector por su nombre o None si no existe."""
        return SectorRepository.get_by_name(name)

    @staticmethod
    def list_active() -> list[Sector]:
        """Lista los sectores activos."""
        return SectorRepository.list_active()

    @staticmethod
    def list(
        *,
        name: str | None = None,
        is_active: bool | None = None,
        chief_id: int | None = None,
        sort_by: str = "name",
        sort_dir: str = "asc",
        page: int = 1,
        per_page: int = 25,
    ) -> tuple[list[Sector], int]:
        """Lista sectores paginados; con chief_id solo el sector del jefe."""
        from core.services.user_service import UserService  # <-- Importación local

        sector_id = None
        if chief_id is not None:
            jefe = UserService.find_by_id(chief_id)
            if not jefe or not jefe.sector_id:
                return [], 0
            sector_id = jefe.sector_id

        return SectorRepository.list_paginated(
            name=name,
            is_active=is_active,
            sector_id=sector_id,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            per_page=per_page,
        )

    @staticmethod
    def create(dto: SectorFormDTO) -> Sector:
        """Crea un sector y sincroniza sus jefes."""
        errors = SectorService._validate_references(dto)
        if errors:
            raise SectorValidationError(errors)

        sector = Sector(
            name=dto.name,
            description=dto.description,
            is_active=dto.is_active,
        )
        sector = SectorRepository.save(sector)
        SectorService._sync_chiefs(sector, dto.chief_ids)
        return sector

    @staticmethod
    def update(sector_id: int, dto: SectorFormDTO) -> Sector:
        """Actualiza un sector y sincroniza sus jefes."""
        # Cargar sector o lanzar error
        sector = SectorRepository.get_by_id(sector_id)
        if sector is None:
            raise SectorNotFoundError()

        # Validar referencias
        errors = SectorService._validate_references(dto, sector_id=sector_id)
        if errors:
            raise SectorValidationError(errors)

        # Asignar nuevos campos
        sector.name = dto.name
        sector.description = dto.description
        sector.is_active = dto.is_active

        # Guardar
        sector = SectorRepository.save(sector)

        # Sincronizar jefes
        SectorService._sync_chiefs(sector, dto.chief_ids)

        return sector

    @staticmethod
    def toggle_active(sector_id: int) -> bool:
        """Activa o desactiva un sector. Devuelve el nuevo estado is_active."""
        sector = SectorRepository.get_by_id(sector_id)
        if sector is None:
            raise SectorNotFoundError()

        if sector.is_active and SectorService._has_active_users(sector_id):
            raise SectorValidationError({"is_active": "sector_has_active_users"})

        sector.is_active = not sector.is_active
        SectorRepository.save(sector)
        return sector.is_active

    @staticmethod
    def destroy(sector_id: int) -> str:
        """Elimina físicamente si no tiene asociaciones; si tiene personal, usuarios, pedidos o
        cupos, desactiva."""
        # Import local: Order/Quota/PersonnelService importan SectorService en cabecera (ciclo).
        from core.services.order_service import OrderService
        from core.services.quota_service import QuotaService
        from core.services.personnel_service import PersonnelService

        sector = SectorRepository.get_by_id(sector_id)
        if sector is None:
            raise SectorNotFoundError()

        has_associations = (
            OrderService.sector_has_orders(sector_id)
            or PersonnelService.sector_has_personnel(sector_id)
            or QuotaService.sector_has_quotas(sector_id)
            or SectorService._has_any_users(sector_id)
        )
        if has_associations:
            if SectorService._has_active_users(sector_id):
                raise SectorValidationError({"is_active": "sector_has_active_users"})
            sector.is_active = False
            SectorRepository.save(sector)
            return "deactivated"

        SectorRepository.delete(sector)
        return "deleted"

    @staticmethod
    def _validate_references(
        data: SectorFormDTO,
        *,
        sector_id: int | None = None,
    ) -> dict[str, str]:
        """Valida nombre único y jefes (sin jefes si el sector queda inactivo)."""
        errors: dict[str, str] = {}

        existing = SectorRepository.get_by_name(data.name)
        if existing is not None and existing.id != sector_id:
            errors["name"] = "name_taken"

        # No asociar jefes a sector que queda inactivo
        if not data.is_active and data.chief_ids:
            errors["chief_ids"] = "chiefs_require_active_sector"

        chief_errors = SectorService._validate_chiefs(
            data.chief_ids,
            sector_id=sector_id,
        )
        errors.update(chief_errors)
        return errors

    @staticmethod
    def _validate_chiefs(chief_ids: list[int], *, sector_id: int | None = None) -> dict[str, str]:
        """Verifica que cada chief_id sea un Jefe activo y libre/del sector."""
        from core.services.user_service import UserService  # <-- Importación local

        errors: dict[str, str] = {}

        for chief_id in chief_ids:
            # Usuario no existe
            user = UserService.find_by_id(chief_id)
            if not user:
                return {"chief_ids": "chief_not_found"}

            # Rol ≠ Jefe de Servicio
            role = RoleService.get(user.role_id)
            if not role or role.name != ROLE_JEFE_DE_SERVICIO:
                return {"chief_ids": "chief_not_jefe"}

            # Usuario inactivo
            if not user.is_active:
                return {"chief_ids": "chief_inactive"}

            # Tiene otro sector_id distinto al que estamos editando
            if user.sector_id is not None and user.sector_id != sector_id:
                return {"chief_ids": "chief_other_sector"}

        return errors

    @staticmethod
    def _sync_chiefs(sector: Sector, new_chief_ids: list[int]) -> None:
        """Sincroniza la lista de jefes del sector (libera y asigna)."""
        from core.exceptions.user import UserValidationError
        from core.services.user_service import UserService

        # IDs numéricos de los jefes que el sector tiene actualmente
        current_chief_ids = {chief.id for chief in sector.chiefs_of_sector}

        # Asegura que new_chief_ids sean enteros por si el formulario mando strings
        new_ids_set = {int(chief_id) for chief_id in new_chief_ids}

        # Liberar a los jefes que estaban en el sector pero ya no estan en la lista
        chiefs_to_remove = current_chief_ids - new_ids_set
        for chief_id in chiefs_to_remove:
            UserService.clear_sector(chief_id)

        # Asignar o mantener a los jefes de la nueva lista
        try:
            for chief_id in new_ids_set:
                UserService.assign_sector(chief_id, sector.id)
        except UserValidationError as error:
            # Defensa: _validate_chiefs ya cubre estos casos; no filtrar como 500.
            code = next(iter(error.errors.values()), "chief_not_found")
            remap = {
                "sector_not_found": "chief_not_found",
                "sector_inactive": "chiefs_require_active_sector",
            }
            raise SectorValidationError({"chief_ids": remap.get(code, code)}) from error

    @staticmethod
    def _has_active_users(sector_id: int) -> bool:
        """Verifica si el sector tiene algún jefe activo asociado."""
        sector = SectorRepository.get_by_id(sector_id)
        if not sector:
            return False

        return any(chief.is_active for chief in sector.chiefs_of_sector)

    @staticmethod
    def _has_any_users(sector_id: int) -> bool:
        """True si el sector tiene al menos un jefe asociado (activo o no)."""
        sector = SectorRepository.get_by_id(sector_id)
        if not sector:
            return False
        return len(sector.chiefs_of_sector) > 0
