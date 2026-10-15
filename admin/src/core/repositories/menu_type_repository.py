"""Acceso a BD para el catálogo de tipos de menú (MenuType). Sin reglas de negocio."""

from sqlalchemy import select

from core.database import db
from core.models.menu_type import MenuType


class MenuTypeRepository:
    """Consultas sobre la tabla menu_types."""

    @staticmethod
    def get_by_id(menu_type_id: int) -> MenuType | None:
        """Obtiene un tipo de menú por id."""
        return db.session.get(MenuType, menu_type_id)

    @staticmethod
    def get_by_name(name: str) -> MenuType | None:
        """Obtiene un tipo de menú por nombre."""
        stmt = select(MenuType).filter_by(name=name.strip())
        return db.session.scalar(stmt)

    @staticmethod
    def list_all() -> list[MenuType]:
        """Lista todos los tipos de menú ordenados por id."""
        stmt = select(MenuType).order_by(MenuType.id)
        return list(db.session.scalars(stmt).all())

