# src/core/repositories/role_repository.py
"""Repositorio de acceso a datos de roles y sus permisos."""

from sqlalchemy import select

from core.database import db
from core.models.permission import Permission
from core.models.role import Role
from core.models.role_permission import RolePermission


class RoleRepository:
    """Acceso a BD de roles (y permisos del rol vía la tabla puente)."""

    @staticmethod
    def get_by_id(role_id: int) -> Role | None:
        """Obtiene un rol por id."""
        return db.session.get(Role, role_id)

    @staticmethod
    def list_all() -> list[Role]:
        """Lista todos los roles ordenados por nombre."""
        return list(db.session.scalars(select(Role).order_by(Role.name)).all())

    @staticmethod
    def list_permission_names(role_id: int) -> list[str]:
        """Nombres de permiso asociados al rol (p. ej. user_index).

        Nota (RULES / capas): este método hace JOIN con `permissions` y
        `role_permissions`. A primera vista choca con “un repo = una entidad”.
        Lo dejamos acá a propósito: en el dominio el rol *tiene* permisos.
        No es un cruce servicio→repo ajeno (eso sí lo prohíbe RULES);
        es leer el propio N:M del rol.
        """
        stmt = (
            select(Permission.name)
            .join(
                RolePermission,
                RolePermission.permission_id == Permission.id,
            )
            .where(RolePermission.role_id == role_id)
            .order_by(Permission.name)
        )
        return list(db.session.scalars(stmt).all())
