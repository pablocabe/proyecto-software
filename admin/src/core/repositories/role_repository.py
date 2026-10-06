# src/core/repositories/role_repository.py
from sqlalchemy import select

from core.database import db
from core.models.role import Role


class RoleRepository:
    """Acceso a BD de roles."""

    @staticmethod
    def get_by_id(role_id: int) -> Role | None:
        return db.session.get(Role, role_id)

    @staticmethod
    def list_all() -> list[Role]:
        return list(db.session.scalars(select(Role).order_by(Role.name)).all())
