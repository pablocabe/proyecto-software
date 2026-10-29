"""Repositorio de acceso a datos de cupos."""

from sqlalchemy import func, select

from core.database import db
from core.models.quota import Quota


class QuotaRepository:
    """Acceso a la base de datos de los cupos."""

    @staticmethod
    def get_by_id(quota_id: int) -> Quota | None:
        """Obtiene un cupo por id."""
        return db.session.get(Quota, quota_id)

    @staticmethod
    def get_by_sector_and_meal(
        sector_id: int,
        meal_type_id: int,
    ) -> Quota | None:
        """Obtiene el cupo de un sector para un tipo de comida."""
        stmt = select(Quota).where(
            Quota.sector_id == sector_id,
            Quota.meal_type_id == meal_type_id,
        )
        return db.session.scalar(stmt)

    @staticmethod
    def get_amount_locked(sector_id: int, meal_type_id: int) -> int:
        """Retorna el cupo de un sector para una comida bloqueando la fila."""
        stmt = (
            select(Quota)
            .where(
                Quota.sector_id == sector_id,
                Quota.meal_type_id == meal_type_id,
            )
            .with_for_update()
        )
        quota = db.session.scalar(stmt)
        return quota.amount if quota else 0

    @staticmethod
    def get_amounts_locked(sector_id: int, meal_type_ids: list[int] | set[int]) -> dict[int, int]:
        """Retorna un mapa {meal_type_id: amount} bloqueando las filas en orden ascendente."""
        if not meal_type_ids:
            return {}

        sorted_ids = sorted(meal_type_ids)
        stmt = (
            select(Quota)
            .where(
                Quota.sector_id == sector_id,
                Quota.meal_type_id.in_(sorted_ids),
            )
            .order_by(Quota.meal_type_id.asc())
            .with_for_update()
        )
        quotas = db.session.scalars(stmt).all()
        return {q.meal_type_id: q.amount for q in quotas}

    @staticmethod
    def exists_for_sector(sector_id: int) -> bool:
        """True si el sector tiene al menos un cupo."""
        return db.session.scalar(
            select(Quota.id).where(Quota.sector_id == sector_id).limit(1)
        ) is not None

    @staticmethod
    def list_paginated(
        *,
        sector_id: int | None = None,
        meal_type_id: int | None = None,
        sort_by: str = "id",
        sort_dir: str = "asc",
        page: int = 1,
        per_page: int = 25,
    ) -> tuple[list[Quota], int]:
        """Lista cupos filtrados, ordenados y paginados; devuelve (items, total)."""

        stmt = select(Quota)

        # Aplicar filtros
        if sector_id is not None:
            stmt = stmt.where(Quota.sector_id == sector_id)

        if meal_type_id is not None:
            stmt = stmt.where(Quota.meal_type_id == meal_type_id)

        # Contar registros antes de paginar
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = db.session.scalar(count_stmt) or 0

        # Aplicar ordenamiento
        sort_columns = {
            "id": Quota.id,
            "sector_id": Quota.sector_id,
            "meal_type_id": Quota.meal_type_id,
            "amount": Quota.amount,
            "created_at": Quota.created_at,
        }

        order_column = sort_columns.get(sort_by, Quota.id)

        if sort_dir == "desc":
            stmt = stmt.order_by(order_column.desc(), Quota.id.desc())
        else:
            stmt = stmt.order_by(order_column.asc(), Quota.id.asc())

        # Limitar la paginación a un máximo de 25 registros
        page = max(1, page)
        per_page = max(1, min(per_page, 25))

        stmt = stmt.offset((page - 1) * per_page).limit(per_page)
        items = list(db.session.scalars(stmt).all())

        return items, total

    @staticmethod
    def save(quota: Quota) -> Quota:
        """Guarda un cupo y confirma la transacción."""
        db.session.add(quota)
        db.session.commit()
        return quota

    @staticmethod
    def delete(quota: Quota) -> None:
        """Elimina un cupo y confirma la transacción."""
        db.session.delete(quota)
        db.session.commit()
