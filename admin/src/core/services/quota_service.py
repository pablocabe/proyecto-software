"""Servicio de lógica de negocio de cupos. Sin Flask."""

from core.exceptions.quota import (
    QuotaForbiddenError,
    QuotaNotFoundError,
    QuotaValidationError,
)
from core.models.quota import Quota
from core.repositories.quota_repository import QuotaRepository
from core.services.sector_service import SectorService
from core.services.meal_type_service import MealTypeService
from core.validators.quota_validator import QuotaFormDTO


class QuotaService:
    """Lógica de negocio de cupos. Sin Flask."""

    @staticmethod
    def sector_has_quotas(sector_id: int) -> bool:
        """True si el sector tiene al menos un cupo asociado."""
        return QuotaRepository.exists_for_sector(sector_id)

    @staticmethod
    def get(
        quota_id: int,
        *,
        chief_id: int | None = None,
    ) -> Quota:
        """Cupo por id; con chief_id solo si pertenece al sector del jefe."""
        quota = QuotaRepository.get_by_id(quota_id)

        if quota is None:
            raise QuotaNotFoundError()

        if chief_id is not None:
            from core.services.user_service import UserService

            jefe = UserService.find_by_id(chief_id)

            if (
                jefe is None
                or jefe.sector_id is None
                or quota.sector_id != jefe.sector_id
            ):
                raise QuotaForbiddenError()

        return quota

    @staticmethod
    def get_by_sector_and_meal(sector_id: int, meal_type_id: int) -> Quota | None:
        """Obtiene el cupo vigente para un sector y tipo de comida."""
        return QuotaRepository.get_by_sector_and_meal(sector_id, meal_type_id)

    @staticmethod
    def get_amount_locked(sector_id: int, meal_type_id: int) -> int:
        """Obtiene el límite de cupo bloqueando la fila."""
        return QuotaRepository.get_amount_locked(sector_id, meal_type_id)

    @staticmethod
    def get_amounts_locked(sector_id: int, meal_type_ids: list[int] | set[int]) -> dict[int, int]:
        """Obtiene los límites de cupo bloqueando las filas en orden determinista."""
        return QuotaRepository.get_amounts_locked(sector_id, meal_type_ids)

    @staticmethod
    def list(
        *,
        sector_id: int | None = None,
        meal_type_id: int | None = None,
        chief_id: int | None = None,
        sort_by: str = "id",
        sort_dir: str = "asc",
        page: int = 1,
        per_page: int = 25,
    ) -> tuple[list[Quota], int]:
        """Lista cupos paginados, acotados al sector del jefe si se indica chief_id."""

        if chief_id is not None:
            from core.services.user_service import UserService

            jefe = UserService.find_by_id(chief_id)

            if jefe is None or jefe.sector_id is None:
                raise QuotaForbiddenError()

            if sector_id is not None and sector_id != jefe.sector_id:
                raise QuotaForbiddenError()

            sector_id = jefe.sector_id

        return QuotaRepository.list_paginated(
            sector_id=sector_id,
            meal_type_id=meal_type_id,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            per_page=per_page,
        )


    @staticmethod
    def create(dto: QuotaFormDTO) -> Quota:
        """Crea un cupo validando reglas de negocio."""
        errors = QuotaService._validate_references(dto)

        if errors:
            raise QuotaValidationError(errors)

        quota = Quota(
            sector_id=dto.sector_id,
            meal_type_id=dto.meal_type_id,
            amount=dto.amount,
        )

        return QuotaRepository.save(quota)

    @staticmethod
    def update(quota_id: int, dto: QuotaFormDTO) -> Quota:
        """Actualiza un cupo validando reglas de negocio."""
        quota = QuotaService.get(quota_id)

        errors = QuotaService._validate_references(
            dto,
            quota_id=quota_id,
            current_quota=quota,
        )

        if errors:
            raise QuotaValidationError(errors)

        quota.sector_id = dto.sector_id
        quota.meal_type_id = dto.meal_type_id
        quota.amount = dto.amount

        return QuotaRepository.save(quota)

    @staticmethod
    def destroy(quota_id: int) -> None:
        """Elimina un cupo."""
        quota = QuotaService.get(quota_id)
        QuotaRepository.delete(quota)

    @staticmethod
    def _validate_references(
        dto: QuotaFormDTO,
        *,
        quota_id: int | None = None,
        current_quota: Quota | None = None,
    ) -> dict[str, str]:
        errors: dict[str, str] = {}

        # Validar que el sector exista
        sector = SectorService.find_by_id(dto.sector_id)

        if sector is None:
            errors["sector_id"] = "sector_not_found"
        elif (
            current_quota is None
            or current_quota.sector_id != dto.sector_id
        ) and not sector.is_active:
            errors["sector_id"] = "sector_inactive"

        # Validar que exista el tipo de comida
        meal_type = MealTypeService.get(dto.meal_type_id)

        if meal_type is None:
            errors["meal_type_id"] = "meal_type_not_found"

        # Evitar cupos duplicados para sector y comida
        existing = QuotaRepository.get_by_sector_and_meal(
            dto.sector_id,
            dto.meal_type_id,
        )

        if existing is not None and existing.id != quota_id:
            errors["meal_type_id"] = "quota_already_exists"

        return errors
