# src/core/services/role_service.py
from core.models.role import Role
from core.repositories.role_repository import RoleRepository


class RoleService:
    """Lógica de negocio de roles. Sin Flask."""

    @staticmethod
    def get(role_id: int) -> Role | None:
        return RoleRepository.get_by_id(role_id)

    @staticmethod
    def list_all() -> list[Role]:
        return RoleRepository.list_all()
