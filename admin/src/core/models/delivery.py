"""Modelo SQLAlchemy de Entrega."""

from datetime import datetime
from sqlalchemy import DateTime, String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from core.database import BaseModel


class Delivery(BaseModel):
    """Entrega de una comida autorizada."""

    __tablename__ = "deliveries"

    id: Mapped[int] = mapped_column(primary_key=True)
    # unique=True garantiza que una autorización se entregue una sola vez
    authorization_id: Mapped[int] = mapped_column(
        ForeignKey("authorizations.id"), unique=True
    )  # idAutorizacion
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))  # idUsuario (EmpComedor)
    delivered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))  # fechaHora
    pickup_person: Mapped[str] = mapped_column(String(100))  # responsable_retiro

    # Relaciones
    authorization: Mapped["Authorization"] = relationship(back_populates="delivery")
    user: Mapped["User"] = relationship()  # El empleado del comedor

    def __repr__(self) -> str:
        """Representación corta para depuración."""
        return (
            f"<Delivery ID: {self.id}, Pickup By: {self.pickup_person}, Auth: "
            f"{self.authorization_id}>"
        )
