"""Modelo SQLAlchemy de Detalle de solicitud."""

from datetime import date
from sqlalchemy import Date, String, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from core.database import BaseModel


class RequestDetail(BaseModel):
    """Solicitud de una comida para un integrante del personal."""

    __tablename__ = "request_details"

    __table_args__ = (
        UniqueConstraint("personnel_id", "meal_date", "meal_type_id", name="uq_person_date_meal"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"))  # idPedido
    personnel_id: Mapped[int] = mapped_column(ForeignKey("personnel.id"))  # idPersonal
    meal_date: Mapped[date] = mapped_column(Date)  # fecha
    condition: Mapped[str] = mapped_column(String(50))  # condicion: Regular/Excepcion
    meal_type_id: Mapped[int] = mapped_column(ForeignKey("meal_types.id"))  # idComida
    menu_type_id: Mapped[int] = mapped_column(ForeignKey("menu_types.id"))  # idMenu

    # Relaciones de navegación
    order: Mapped["Order"] = relationship(back_populates="requests")
    personnel: Mapped["Personnel"] = relationship()
    meal_type: Mapped["MealType"] = relationship()
    menu_type: Mapped["MenuType"] = relationship()

    # Una solicitud puede tener una autorizacion (0..1)
    authorization: Mapped["Authorization | None"] = relationship(
        back_populates="request_detail", uselist=False, cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        """Representación corta para depuración."""
        return (
            f"<RequestDetail ID: {self.id}, Personnel: {self.personnel_id}, Condition: "
            f"{self.condition}>"
        )
