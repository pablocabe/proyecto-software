# src/core/repositories/sector_repository.py
from sqlalchemy import select, func, exists

from core.database import db
from core.models import Sector, Personnel
from core.models.order import Order
from core.models.quota import Quota


class SectorRepository:
    """Acceso a BD de la entidad Sector. No toma decisiones de negocio"""

    @staticmethod
    def get_by_id(sector_id: int) -> Sector | None:
        return db.session.get(Sector, sector_id)

    @staticmethod
    def get_by_name(name: str) -> Sector | None:
        # filter_by busca en la columna 'name' y first() trae el primer resultado o None
        return db.session.query(Sector).filter_by(name=name).first()

    @staticmethod
    def save(sector: Sector) -> Sector:
        db.session.add(sector)
        db.session.commit()
        return sector

    @staticmethod
    def delete(sector: Sector) -> None:
        db.session.delete(sector)
        db.session.commit()

    @staticmethod
    def list_active() -> list[Sector]:
        stmt = (
            select(Sector)
            .where(Sector.is_active.is_(True))
            .order_by(Sector.name)
        )
        return list(db.session.scalars(stmt).all())

    @staticmethod
    def list_all() -> list[Sector]:
        stmt = select(Sector).order_by(Sector.name)
        return list(db.session.scalars(stmt).all())

    @staticmethod
    def list_paginated(
        *,
        name: str | None = None,
        is_active: bool | None = None,
        sector_id: int | None = None,
        sort_by: str = "name",
        sort_dir: str = "asc",
        page: int = 1,
        per_page: int = 25,
    ) -> tuple[list[Sector], int]:

        stmt = select(Sector)
        #Aplicar filtros
        if name:
            stmt = stmt.where(Sector.name.ilike(f"%{name}%"))
        if is_active is not None:
            stmt = stmt.where(Sector.is_active.is_(is_active))
        if sector_id is not None:
            #Filtrar por el sector_id de un jefe específico
            stmt = stmt.where(Sector.id == sector_id)

        #Aplicar ordenamiento. Solo permitimos ordenar por name o created_at
        order_column = Sector.created_at if sort_by == "created_at" else Sector.name

        if sort_dir == "desc":
            stmt = stmt.order_by(order_column.desc())
        else:
            stmt = stmt.order_by(order_column.asc())

        #Calcular el total de registros (antes de aplicar limit y offset)
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = db.session.scalar(count_stmt) or 0

        #Aplicar paginación
        stmt = stmt.offset((page - 1) * per_page).limit(per_page)
        items = list(db.session.scalars(stmt).all())

        return items, total

    @staticmethod
    def has_personnel(sector_id: int) -> bool:
        stmt = select(exists().where(Personnel.sector_id == sector_id))
        return db.session.scalar(stmt) or False

    @staticmethod
    def has_history(sector_id: int) -> bool:
        """Verifica si el sector tiene pedidos de viandas, cupos asignados o personal vinculado."""
        has_orders = db.session.scalar(
            select(func.count()).select_from(Order).where(Order.sector_id == sector_id)
        ) or 0
        has_quotas = db.session.scalar(
            select(func.count()).select_from(Quota).where(Quota.sector_id == sector_id)
        ) or 0
        has_pers = db.session.scalar(
            select(func.count()).select_from(Personnel).where(Personnel.sector_id == sector_id)
        ) or 0

        return (has_orders + has_quotas + has_pers) > 0
