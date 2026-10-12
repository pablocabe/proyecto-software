
from core.models.meal_type import MealType
from core.repositories.meal_type_repository import MealTypeRepository


class MealTypeService:
    """Servicio de consulta de los tipos de comida."""

    @staticmethod
    def get(meal_type_id: int) -> MealType | None:
        return MealTypeRepository.get_by_id(meal_type_id)

    @staticmethod
    def get_by_type(meal_type: str) -> MealType | None:
        return MealTypeRepository.get_by_type(meal_type)

    @staticmethod
    def list_all() -> list[MealType]:
        return MealTypeRepository.list_all()
