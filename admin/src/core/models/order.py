"""Modelo SQLAlchemy de Pedido."""

from datetime import date, datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import BaseModel

if TYPE_CHECKING:
    from core.models.sector import Sector
    from core.models.user import User
    from core.models.request_detail import RequestDetail


class Order(BaseModel):
    """Pedido de comidas de un sector."""

    __tablename__ = "orders"
    __table_args__ = (
        UniqueConstraint("sector_id", "load_date", name="uq_orders_sector_load_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    load_date: Mapped[date] = mapped_column(Date, nullable=False)

    service_chief_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)

    sector_id: Mapped[int] = mapped_column(Integer, ForeignKey("sectors.id"), nullable=False)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    rejection_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)

    sector: Mapped["Sector"] = relationship()
    service_chief: Mapped["User"] = relationship()
    requests: Mapped[list["RequestDetail"]] = relationship(back_populates="order")
