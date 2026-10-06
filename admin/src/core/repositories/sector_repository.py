# src/core/repositories/sector_repository.py
from sqlalchemy import select

from core.database import db
from core.models.sector import Sector


class SectorRepository:
    """Acceso a BD de sectores."""

    @staticmethod
    def get_by_id(sector_id: int) -> Sector | None:
        return db.session.get(Sector, sector_id)

    @staticmethod
    def list_active() -> list[Sector]:
        stmt = (
            select(Sector)
            .where(Sector.is_active.is_(True))
            .order_by(Sector.name)
        )
        return list(db.session.scalars(stmt).all())
