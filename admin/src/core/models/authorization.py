"""Modelo SQLAlchemy de Autorización."""

from datetime import datetime
from sqlalchemy import DateTime, String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from core.database import BaseModel


class Authorization(BaseModel):
    """Autorización (o rechazo) de una solicitud."""

    __tablename__ = "authorizations"

    id: Mapped[int] = mapped_column(primary_key=True)
    # unique=True garantiza la relación 1 a 1 con la solicitud
    request_detail_id: Mapped[int] = mapped_column(
        ForeignKey("request_details.id", ondelete="CASCADE"), unique=True
    )  # idSolicitud
    status: Mapped[str] = mapped_column(String(50))  # Estado: Autorizada/Rechazada
    previous_status: Mapped[str | None] = mapped_column(String(50), nullable=True, default=None)
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))  # fechaHora
    authorizer_id: Mapped[int] = mapped_column(ForeignKey("users.id"))  # idQuienAutoriza

    # Relaciones
    request_detail: Mapped["RequestDetail"] = relationship(back_populates="authorization")
    authorizer: Mapped["User"] = relationship()

    # Una autorización tiene una sola entrega (0..1)
    delivery: Mapped["Delivery | None"] = relationship(
        back_populates="authorization", uselist=False
    )

    def __repr__(self) -> str:
        """Representación corta para depuración."""
        return (
            f"<Authorization ID: {self.id}, Status: {self.status}, RequestDetail: "
            f"{self.request_detail_id}>"
        )
