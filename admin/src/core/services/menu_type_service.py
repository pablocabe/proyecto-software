"""Lógica de negocio del catálogo de tipos de menú. Sin Flask."""

from core.models.menu_type import MenuType
from core.repositories.menu_type_repository import MenuTypeRepository


class MenuTypeService:
    """Servicio para consultas y reglas de tipos de menú."""

    @staticmethod
    def get(menu_type_id: int) -> MenuType | None:
        return MenuTypeRepository.get_by_id(menu_type_id)

    @staticmethod
    def get_by_name(name: str) -> MenuType | None:
        return MenuTypeRepository.get_by_name(name)

    @staticmethod
    def list_all() -> list[MenuType]:
        return MenuTypeRepository.list_all()
