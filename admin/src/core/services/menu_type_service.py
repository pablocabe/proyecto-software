"""Lógica de negocio del catálogo de tipos de menú. Sin Flask."""

from core.models.menu_type import MenuType
from core.repositories.menu_type_repository import MenuTypeRepository


class MenuTypeService:
    """Servicio para consultas y reglas de tipos de menú."""

    @staticmethod
    def get(menu_type_id: int) -> MenuType | None:
        """Tipo de menú por id, o None si no existe."""
        return MenuTypeRepository.get_by_id(menu_type_id)

    @staticmethod
    def get_by_name(name: str) -> MenuType | None:
        """Tipo de menú por nombre, o None si no existe."""
        return MenuTypeRepository.get_by_name(name)

    @staticmethod
    def list_all() -> list[MenuType]:
        """Lista todos los tipos de menú."""
        return MenuTypeRepository.list_all()
