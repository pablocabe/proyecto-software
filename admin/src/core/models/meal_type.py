"""Modelo SQLAlchemy de Tipo de comida."""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import BaseModel


# Modelo para los tipos de comida (desayuno, almuerzo, merienda y cena)
class MealType(BaseModel):
    """Tipo de comida (desayuno, almuerzo, merienda, cena)."""

    __tablename__ = "meal_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    type: Mapped[str] = mapped_column(String(15), nullable=False, unique=True)

    quotas_of_meal_type: Mapped[list["Quota"]] = relationship(back_populates="meal_type")

    @property
    def name(self) -> str:
        """Nombre del tipo de comida."""
        return self.type

    def __repr__(self) -> str:
        """Representación corta para depuración."""
        return f"<MealType ID: {self.id}, Type: {self.type}>"
