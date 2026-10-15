"""Modelo SQLAlchemy de Configuración del sistema."""

from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from core.database import BaseModel

# No utilizamos CheckConstraint para items_per_page porque es muy restrictivo
class SystemSetting(BaseModel):
    """Configuración global del sistema (una sola fila)."""
    __tablename__ = "system_settings"
    # Una sola fila: el id queda fijo en 1 y el check impide crear otra
    __table_args__ = (CheckConstraint("id = 1", name="ck_system_settings_singleton"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Cantidad de elementos por página en los listados
    items_per_page: Mapped[int] = mapped_column(Integer, nullable=False, default=25)
    # Deshabilita el sitio para mantenimiento
    is_maintenance: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    maintenance_message: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        return (
            f"<SystemSetting items_per_page: {self.items_per_page}, "
            f"maintenance: {self.is_maintenance}>"
        )
