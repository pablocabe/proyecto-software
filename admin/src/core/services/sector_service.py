# src/core/services/sector_service.py
from core.models.sector import Sector
from core.repositories.sector_repository import SectorRepository


class SectorService:
    """Lógica de negocio de sectores. Sin Flask."""

    @staticmethod
    def get(sector_id: int) -> Sector | None:
        return SectorRepository.get_by_id(sector_id)

    @staticmethod
    def list_active() -> list[Sector]:
        return SectorRepository.list_active()
