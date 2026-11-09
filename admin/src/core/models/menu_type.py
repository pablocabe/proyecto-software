"""Modelo SQLAlchemy de Tipo de menú."""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import BaseModel


class MenuType(BaseModel):
    """Tipo de menú."""

    __tablename__ = "menu_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)

    # Relación uno a muchos: un tipo de menú puede ser asignado a varios integrantes del personal
    personnel: Mapped[list["Personnel"]] = relationship(back_populates="menu_type")

    def __repr__(self) -> str:
        """Representación corta para depuración."""
        return f"<MenuType ID: {self.id}, Name: {self.name}>"
