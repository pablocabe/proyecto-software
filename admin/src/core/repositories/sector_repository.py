# src/core/repositories/sector_repository.py
"""Repositorio de acceso a datos de sectores."""

from sqlalchemy import select, func

from core.database import db
from core.models import Sector


class SectorRepository:
    """Acceso a BD de la entidad Sector. No consulta otras tablas."""

    @staticmethod
    def get_by_id(sector_id: int) -> Sector | None:
        """Obtiene un sector por id."""
        return db.session.get(Sector, sector_id)

    @staticmethod
    def get_by_name(name: str) -> Sector | None:
        """Obtiene un sector por nombre exacto."""
        # filter_by busca en la columna 'name' y first() trae el primer resultado o None
        return db.session.query(Sector).filter_by(name=name).first()

    @staticmethod
    def save(sector: Sector) -> Sector:
        """Guarda un sector y confirma la transacción."""
        db.session.add(sector)
        db.session.commit()
        return sector

    @staticmethod
    def delete(sector: Sector) -> None:
        """Elimina un sector y confirma la transacción."""
        db.session.delete(sector)
        db.session.commit()

    @staticmethod
    def list_active() -> list[Sector]:
        """Lista los sectores activos ordenados por nombre."""
        stmt = (
            select(Sector)
            .where(Sector.is_active.is_(True))
            .order_by(Sector.name)
        )
        return list(db.session.scalars(stmt).all())

    @staticmethod
    def list_all() -> list[Sector]:
        """Lista todos los sectores ordenados por nombre."""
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
        """Lista sectores filtrados, ordenados y paginados; devuelve (items, total)."""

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
