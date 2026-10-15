# src/core/services/role_service.py
"""Servicio de lógica de negocio de roles. Sin Flask."""

from core.models.role import Role
from core.repositories.role_repository import RoleRepository


class RoleService:
    """Lógica de negocio de roles. Sin Flask."""

    @staticmethod
    def get(role_id: int) -> Role | None:
        """Rol por id, o None si no existe."""
        return RoleRepository.get_by_id(role_id)

    @staticmethod
    def list_all() -> list[Role]:
        """Lista todos los roles."""
        return RoleRepository.list_all()

    @staticmethod
    def list_permission_names(role_id: int) -> list[str]:
        """Nombres de permisos asignados al rol."""
        return RoleRepository.list_permission_names(role_id)
