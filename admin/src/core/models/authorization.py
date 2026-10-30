"""Modelo SQLAlchemy de Autorización."""

from datetime import datetime
from sqlalchemy import DateTime, String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from core.database import BaseModel

class Authorization(BaseModel):
    """Autorización (o rechazo) de una solicitud."""
    __tablename__ = 'authorizations'

    id: Mapped[int] = mapped_column(primary_key=True)
    # unique=True garantiza la relación 1 a 1 con la solicitud
    request_detail_id: Mapped[int] = mapped_column(ForeignKey('request_details.id'), unique=True) # idSolicitud
    status: Mapped[str] = mapped_column(String(50)) # Estado: Autorizada/Rechazada
    processed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True)) # fechaHora
    authorizer_id: Mapped[int] = mapped_column(ForeignKey('users.id')) # idQuienAutoriza

        # Relaciones
    request_detail: Mapped["RequestDetail"] = relationship(back_populates="authorization")
    authorizer: Mapped["User"] = relationship()
    
    # Una autorización tiene una sola entrega (0..1)
    delivery: Mapped["Delivery | None"] = relationship(back_populates="authorization", uselist=False)

    @property
    def is_delivered(self) -> bool:
        """Indica si la autorización ya cuenta con una entrega registrada."""
        return self.delivery is not None

    def __repr__(self) -> str:
        return f"<Authorization ID: {self.id}, Status: {self.status}, RequestDetail: {self.request_detail_id}>"