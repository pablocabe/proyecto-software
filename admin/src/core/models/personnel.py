"""Modelo SQLAlchemy de Personal."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import BaseModel


class Personnel(BaseModel):
    """Integrante del personal del hospital."""

    __tablename__ = "personnel"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    last_name: Mapped[str] = mapped_column(String(50), nullable=False)
    dni: Mapped[str] = mapped_column(String(8), nullable=False, unique=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relación 0..1 con User (un integrante de personal puede tener o no una cuenta de usuario
    # asociada)
    user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id"), unique=True, nullable=True
    )

    # Relación 0..1 con Sector (un personal pertenece a un sector o puede estar sin asignar)
    sector_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("sectors.id"), nullable=True)

    # Relación obligatoria con TipoPersonal (PersonalType)
    personnel_type_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("personnel_types.id"), nullable=False
    )

    # Relación con TipoMenu (MenuType): tipo de menú preferido/asignado
    menu_type_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("menu_types.id"), nullable=True
    )

    # Relaciones SQLAlchemy
    user: Mapped["User | None"] = relationship(back_populates="personnel")
    sector: Mapped["Sector | None"] = relationship(back_populates="personnel")
    personnel_type: Mapped["PersonnelType"] = relationship(back_populates="personnel")
    menu_type: Mapped["MenuType | None"] = relationship(back_populates="personnel")

    def __repr__(self) -> str:
        """Representación corta para depuración."""
        return f"<Personnel DNI: {self.dni}, Name: {self.first_name} {self.last_name}>"
