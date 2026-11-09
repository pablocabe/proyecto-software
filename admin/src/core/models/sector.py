"""Modelo SQLAlchemy de Sector."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import BaseModel


class Sector(BaseModel):
    """Sector del hospital."""

    __tablename__ = "sectors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    description: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    # chiefs_of_sector es una relación de uno a muchos (list)con la tabla users porque un sector
    # puede tener muchos jefes
    chiefs_of_sector: Mapped[list["User"]] = relationship(back_populates="sector")
    # personnel es la relación uno a muchos con la tabla personnel (personal asignado a este sector)
    personnel: Mapped[list["Personnel"]] = relationship(back_populates="sector")
    quotas_of_sector: Mapped[list["Quota"]] = relationship(back_populates="sector")

    def __repr__(self) -> str:
        """Representación corta para depuración."""
        return f"<Sector ID: {self.id}, Name: {self.name}>"
