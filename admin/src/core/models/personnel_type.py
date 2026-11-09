"""Modelo SQLAlchemy de Tipo de personal."""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import BaseModel


class PersonnelType(BaseModel):
    """Tipo de personal."""

    __tablename__ = "personnel_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)

    # Relación uno a muchos: un tipo de personal agrupa a varios integrantes del personal
    personnel: Mapped[list["Personnel"]] = relationship(back_populates="personnel_type")

    def __repr__(self) -> str:
        """Representación corta para depuración."""
        return f"<PersonnelType ID: {self.id}, Name: {self.name}>"
