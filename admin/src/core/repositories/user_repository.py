# src/core/repositories/user_repository.py
from sqlalchemy import Select, asc, desc, func, or_, select

from core.database import db
from core.models.authorization import Authorization
from core.models.delivery import Delivery
from core.models.order import Order
from core.models.personnel import Personnel
from core.models.user import User

_SORT_FIELDS = frozenset({"created_at", "name", "email"})


class UserRepository:
    """Acceso a BD de la entidad User. No consulta otras tablas."""

    @staticmethod
    def get_by_id(user_id: int) -> User | None:
        return db.session.get(User, user_id)

    @staticmethod
    def get_by_email(email: str) -> User | None:
        return db.session.scalar(select(User).filter_by(email=email))

    @staticmethod
    def get_by_dni(dni: str) -> User | None:
        return db.session.scalar(select(User).filter_by(dni=dni))

    @staticmethod
    def list_all() -> list[User]:
        return list(db.session.scalars(select(User)).all())

    @staticmethod
    def list_paginated(
        *,
        email: str | None = None,
        name: str | None = None,
        dni: str | None = None,
        is_active: bool | None = None,
        role_id: int | None = None,
        sector_id: int | None = None,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
        page: int = 1,
        per_page: int = 25,
    ) -> tuple[list[User], int]:
        """Lista usuarios con filtros combinables, orden y paginación.

        Devuelve (filas de la página, total de filas que cumplen los filtros).
        Los filtros vacíos se ignoran; los presentes se aplican todos a la vez.
        """
        stmt: Select[tuple[User]] = select(User)
        stmt = UserRepository._apply_filters(
            stmt,
            email=email,
            name=name,
            dni=dni,
            is_active=is_active,
            role_id=role_id,
            sector_id=sector_id,
        )

        total = db.session.scalar(
            select(func.count()).select_from(stmt.subquery())
        ) or 0

        stmt = UserRepository._apply_sort(stmt, sort_by=sort_by, sort_dir=sort_dir)

        page = max(1, page)
        per_page = max(1, per_page) # No limitamos artificialmente el máximo, permitimos lo que dicte SystemSetting
        stmt = stmt.offset((page - 1) * per_page).limit(per_page)

        items = list(db.session.scalars(stmt).all())
        return items, total

    @staticmethod
    def save(user: User) -> User:
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def delete(user: User) -> None:
        """Borrado físico. Solo usarlo cuando el servicio confirme que no hay historial."""
        # Si tiene un personnel asociado por sync_user_as_personnel, desvinculamos o limpiamos la FK
        linked_person = db.session.scalar(select(Personnel).where(Personnel.user_id == user.id))
        if linked_person is not None:
            linked_person.user_id = None
            db.session.add(linked_person)

        db.session.delete(user)
        db.session.commit()

    @staticmethod
    def has_history(user_id: int) -> bool:
        """Verifica si el usuario creó pedidos, firmó autorizaciones o registró entregas."""
        has_orders = db.session.scalar(
            select(func.count()).select_from(Order).where(Order.service_chief_id == user_id)
        ) or 0
        has_auths = db.session.scalar(
            select(func.count()).select_from(Authorization).where(Authorization.authorizer_id == user_id)
        ) or 0
        has_deliveries = db.session.scalar(
            select(func.count()).select_from(Delivery).where(Delivery.user_id == user_id)
        ) or 0

        return (has_orders + has_auths + has_deliveries) > 0

    @staticmethod
    def _apply_filters(
        stmt: Select[tuple[User]],
        *,
        email: str | None,
        name: str | None,
        dni: str | None,
        is_active: bool | None,
        role_id: int | None,
        sector_id: int | None,
    ) -> Select[tuple[User]]:
        if email:
            stmt = stmt.where(User.email.ilike(f"%{email.strip()}%"))
        if name:
            term = f"%{name.strip()}%"
            stmt = stmt.where(
                or_(
                    User.first_name.ilike(term),
                    User.last_name.ilike(term),
                )
            )
        if dni:
            stmt = stmt.where(User.dni.ilike(f"%{dni.strip()}%"))
        if is_active is not None:
            stmt = stmt.where(User.is_active.is_(is_active))
        if role_id is not None:
            stmt = stmt.where(User.role_id == role_id)
        if sector_id is not None:
            stmt = stmt.where(User.sector_id == sector_id)
        return stmt

    @staticmethod
    def _apply_sort(
        stmt: Select[tuple[User]],
        *,
        sort_by: str,
        sort_dir: str,
    ) -> Select[tuple[User]]:
        direction = asc if sort_dir == "asc" else desc
        field = sort_by if sort_by in _SORT_FIELDS else "created_at"

        if field == "name":
            return stmt.order_by(
                direction(User.last_name),
                direction(User.first_name),
            )
        if field == "email":
            return stmt.order_by(direction(User.email))
        return stmt.order_by(direction(User.created_at))

    @staticmethod
    def list_by_role_and_sector(role_id: int, sector_id: int | None = None) -> list[User]:
        """Lista usuarios por rol. Si se pasa un sector_id, incluye a los libres (sector_id is None) y a los que ya pertenecen a ese sector_id.
        Si no se pasa sector_id, solo trae a los libres."""
        stmt = select(User).where(User.role_id == role_id)

        if sector_id is not None:
            # Traer los que están libres O los que ya están en el sector que estamos editando
            stmt = stmt.where(
                or_(
                    User.sector_id.is_(None),
                    User.sector_id == sector_id
                )
            )
        else:
            # Si es un alta (sector_id es None), solo traer los que están libres
            stmt = stmt.where(User.sector_id.is_(None))

        # Ordenar alfabéticamente para que el menú del HTML sea fácil de leer
        stmt = stmt.order_by(User.last_name, User.first_name)

        return list(db.session.scalars(stmt).all())
