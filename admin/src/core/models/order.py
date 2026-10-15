"""Modelo SQLAlchemy de Pedido."""

from datetime import date

from sqlalchemy import Date, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import BaseModel


class Order(BaseModel):
    """Pedido de comidas de un sector."""
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    load_date: Mapped[date] = mapped_column(
        Date,
        nullable=False
    )

    service_chief_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )


    sector_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("sectors.id"),
        nullable=False
    )

    sector: Mapped["Sector"] = relationship()
    service_chief: Mapped["User"] = relationship()
    requests: Mapped[list["RequestDetail"]] = relationship(back_populates="order")
    