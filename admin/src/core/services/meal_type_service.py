"""Servicio de consulta de tipos de comida. Sin Flask."""

from core.models.meal_type import MealType
from core.repositories.meal_type_repository import MealTypeRepository


class MealTypeService:
    """Servicio de consulta de los tipos de comida."""

    @staticmethod
    def get(meal_type_id: int) -> MealType | None:
        """Tipo de comida por id, o None si no existe."""
        return MealTypeRepository.get_by_id(meal_type_id)

    @staticmethod
    def get_by_type(meal_type: str) -> MealType | None:
        """Tipo de comida por su valor de tipo, o None si no existe."""
        return MealTypeRepository.get_by_type(meal_type)

    @staticmethod
    def list_all() -> list[MealType]:
        """Lista todos los tipos de comida."""
        return MealTypeRepository.list_all()
