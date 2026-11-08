"""Modelo SQLAlchemy de Configuración del sistema."""

from datetime import datetime, time

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Integer,
    String,
    Time,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from core.constants.meal_hours import DEFAULT_ORDER_CUTOFF, MEAL_WINDOW_DEFAULTS
from core.database import BaseModel


def _clock_column(value: time) -> Mapped[time]:
    """Hora de reloj, sin zona. El default de Python y el de Postgres coinciden."""
    clock = value.strftime("%H:%M:%S")
    return mapped_column(
        Time,
        nullable=False,
        default=value,
        server_default=text(f"'{clock}'"),
    )


_WINDOWS = {window.key: window for window in MEAL_WINDOW_DEFAULTS}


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
    # Inicio y fin de cada comida. El comedor elige la comida en curso con estos rangos.
    breakfast_start: Mapped[time] = _clock_column(_WINDOWS["breakfast"].start)
    breakfast_end: Mapped[time] = _clock_column(_WINDOWS["breakfast"].end)
    lunch_start: Mapped[time] = _clock_column(_WINDOWS["lunch"].start)
    lunch_end: Mapped[time] = _clock_column(_WINDOWS["lunch"].end)
    snack_start: Mapped[time] = _clock_column(_WINDOWS["snack"].start)
    snack_end: Mapped[time] = _clock_column(_WINDOWS["snack"].end)
    dinner_start: Mapped[time] = _clock_column(_WINDOWS["dinner"].start)
    dinner_end: Mapped[time] = _clock_column(_WINDOWS["dinner"].end)
    # Hora límite del día anterior para cargar, modificar o eliminar un pedido.
    order_cutoff: Mapped[time] = _clock_column(DEFAULT_ORDER_CUTOFF)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        """Representación corta para depuración."""
        return (
            f"<SystemSetting items_per_page: {self.items_per_page}, "
            f"maintenance: {self.is_maintenance}>"
        )
