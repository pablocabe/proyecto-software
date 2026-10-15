"""Repositorio de acceso a datos de tipos de comida."""

from sqlalchemy import select

from core.database import db
from core.models.meal_type import MealType


class MealTypeRepository:
    """Acceso a la base de datos de los tipos de comida."""

    @staticmethod
    def get_by_id(meal_type_id: int) -> MealType | None:
        """Obtiene un tipo de comida por id."""
        return db.session.get(MealType, meal_type_id)

    @staticmethod
    def get_by_type(meal_type: str) -> MealType | None:
        """Obtiene un tipo de comida por su nombre."""
        stmt = select(MealType).where(MealType.type == meal_type)
        return db.session.scalar(stmt)

    @staticmethod
    def list_all() -> list[MealType]:
        """Lista todos los tipos de comida ordenados por id."""
        stmt = select(MealType).order_by(MealType.id)
        return list(db.session.scalars(stmt).all())
