"""Modelo SQLAlchemy de Cupo."""

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import BaseModel


class Quota(BaseModel):
    """Cupo de comidas por sector y tipo de comida."""

    __tablename__ = "quotas"
    # El enunciado pide un solo cupo vigente por sector y tipo de comida
    __table_args__ = (
        UniqueConstraint("sector_id", "meal_type_id", name="uq_quota_sector_meal_type"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    amount: Mapped[int] = mapped_column(
        Integer,
        CheckConstraint("amount > 0", name="check_amount_positive"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    sector_id: Mapped[int] = mapped_column(Integer, ForeignKey("sectors.id"), nullable=False)
    meal_type_id: Mapped[int] = mapped_column(Integer, ForeignKey("meal_types.id"), nullable=False)

    meal_type: Mapped["MealType"] = relationship(back_populates="quotas_of_meal_type")
    sector: Mapped["Sector"] = relationship(back_populates="quotas_of_sector")

    def __repr__(self) -> str:
        """Representación corta para depuración."""
        return (
            f"<Quota ID: {self.id}, Sector: {self.sector_id}, "
            f"MealType: {self.meal_type_id}, Amount: {self.amount}>"
        )
