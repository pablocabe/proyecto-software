"""Acceso a BD de la entidad Personnel. Sin reglas de negocio."""

from sqlalchemy import Select, asc, desc, func, or_, select
from sqlalchemy.orm import selectinload

from core.database import db
from core.models.personnel import Personnel
from core.models.request_detail import RequestDetail

_SORT_FIELDS = frozenset({"created_at", "name", "dni"})


class PersonnelRepository:
    """Acceso a BD de la entidad Personnel."""

    @staticmethod
    def get_by_id(person_id: int) -> Personnel | None:
        """Obtiene una persona por id."""
        return db.session.get(Personnel, person_id)

    @staticmethod
    def get_by_dni(dni: str) -> Personnel | None:
        """Obtiene una persona por DNI."""
        return db.session.scalar(select(Personnel).filter_by(dni=dni.strip()))

    @staticmethod
    def get_by_user_id(user_id: int) -> Personnel | None:
        """Obtiene la persona vinculada a un usuario."""
        return db.session.scalar(select(Personnel).filter_by(user_id=user_id))

    @staticmethod
    def list_all() -> list[Personnel]:
        """Lista todo el personal."""
        return list(db.session.scalars(select(Personnel)).all())

    @staticmethod
    def list_active_by_type_id(personnel_type_id: int) -> list[Personnel]:
        """Lista el personal activo de un tipo específico ordenado por apellido y nombre."""
        stmt = (
            select(Personnel)
            .where(
                Personnel.personnel_type_id == personnel_type_id,
                Personnel.is_active.is_(True),
            )
            .order_by(
                Personnel.last_name.asc(),
                Personnel.first_name.asc(),
                Personnel.id.asc(),
            )
        )
        return list(db.session.scalars(stmt).all())

    @staticmethod
    def list_paginated(
        *,
        dni: str | None = None,
        name: str | None = None,
        sector_id: int | None = None,
        personnel_type_id: int | None = None,
        is_active: bool | None = None,
        sector_or_resident_type: tuple[int, int] | None = None,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
        page: int = 1,
        per_page: int = 25,
    ) -> tuple[list[Personnel], int]:
        """Lista personal con filtros combinables, orden y paginación.

        `sector_or_resident_type` = (sector_id, residente_type_id): alcance del
        Jefe — personal del sector o de tipo Residente. Si se usa, ignora
        `sector_id` suelto.

        Devuelve (filas de la página actual, total de filas que cumplen los filtros).
        """
        stmt: Select[tuple[Personnel]] = select(Personnel)
        stmt = PersonnelRepository._apply_filters(
            stmt,
            dni=dni,
            name=name,
            sector_id=sector_id,
            personnel_type_id=personnel_type_id,
            is_active=is_active,
            sector_or_resident_type=sector_or_resident_type,
        )

        total = db.session.scalar(select(func.count()).select_from(stmt.subquery())) or 0

        stmt = PersonnelRepository._apply_sort(stmt, sort_by=sort_by, sort_dir=sort_dir)

        # El tope (≤25) lo impone Ajustes / callers vía items_per_page.
        page = max(1, page)
        per_page = max(1, per_page)
        stmt = stmt.offset((page - 1) * per_page).limit(per_page)

        items = list(db.session.scalars(stmt).all())
        return items, total

    @staticmethod
    def save(person: Personnel) -> Personnel:
        """Guarda o actualiza una persona en la base de datos."""
        db.session.add(person)
        db.session.commit()
        return person

    @staticmethod
    def save_with_flush(person: Personnel) -> Personnel:
        """Agrega la persona y hace flush sin commit (transacción del llamador)."""
        db.session.add(person)
        db.session.flush()
        return person

    @staticmethod
    def commit() -> None:
        """Confirma la transacción activa."""
        db.session.commit()

    @staticmethod
    def rollback() -> None:
        """Deshace la transacción activa."""
        db.session.rollback()

    @staticmethod
    def delete(person: Personnel) -> None:
        """Borrado físico. Solo usar cuando el servicio confirme que no hay historial."""
        db.session.delete(person)
        db.session.commit()

    @staticmethod
    def has_history(person_id: int) -> bool:
        """Verifica si la persona tiene solicitudes o comidas asociadas en el historial."""
        stmt = (
            select(func.count())
            .select_from(RequestDetail)
            .where(RequestDetail.personnel_id == person_id)
        )
        count = db.session.scalar(stmt) or 0
        return count > 0

    @staticmethod
    def exists_for_sector(sector_id: int) -> bool:
        """True si hay personal fijo asignado a ese sector."""
        return (
            db.session.scalar(select(Personnel.id).where(Personnel.sector_id == sector_id).limit(1))
            is not None
        )

    @staticmethod
    def _apply_filters(
        stmt: Select[tuple[Personnel]],
        *,
        dni: str | None,
        name: str | None,
        sector_id: int | None,
        personnel_type_id: int | None,
        is_active: bool | None,
        sector_or_resident_type: tuple[int, int] | None = None,
    ) -> Select[tuple[Personnel]]:
        """Aplica filtros opcionales de listado al Select de personal."""
        if dni:
            stmt = stmt.where(Personnel.dni.ilike(f"%{dni.strip()}%"))
        if name:
            term = f"%{name.strip()}%"
            stmt = stmt.where(
                or_(
                    Personnel.first_name.ilike(term),
                    Personnel.last_name.ilike(term),
                )
            )
        if sector_or_resident_type is not None:
            scope_sector_id, resident_type_id = sector_or_resident_type
            stmt = stmt.where(
                or_(
                    Personnel.sector_id == scope_sector_id,
                    Personnel.personnel_type_id == resident_type_id,
                )
            )
        elif sector_id is not None:
            stmt = stmt.where(Personnel.sector_id == sector_id)
        if personnel_type_id is not None:
            stmt = stmt.where(Personnel.personnel_type_id == personnel_type_id)
        if is_active is not None:
            stmt = stmt.where(Personnel.is_active.is_(is_active))
        return stmt

    @staticmethod
    def _apply_sort(
        stmt: Select[tuple[Personnel]],
        *,
        sort_by: str,
        sort_dir: str,
    ) -> Select[tuple[Personnel]]:
        """Ordena el Select por el campo permitido o created_at."""
        direction = asc if sort_dir == "asc" else desc
        field = sort_by if sort_by in _SORT_FIELDS else "created_at"

        if field == "name":
            return stmt.order_by(
                direction(Personnel.last_name),
                direction(Personnel.first_name),
            )
        if field == "dni":
            return stmt.order_by(direction(Personnel.dni))
        return stmt.order_by(direction(Personnel.created_at))

    @staticmethod
    def get_by_ids(personnel_ids: set[int]) -> list[Personnel]:
        """Obtiene personas por sus IDs con su tipo de personal cargado."""
        if not personnel_ids:
            return []
        query = (
            select(Personnel)
            .options(selectinload(Personnel.personnel_type))
            .where(Personnel.id.in_(personnel_ids))
        )
        return list(db.session.execute(query).scalars().all())
