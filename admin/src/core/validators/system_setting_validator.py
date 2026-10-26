"""DTO de ajustes del sistema (enunciado §8 y horarios de la etapa 2)."""

from datetime import time

from pydantic import BaseModel, Field, ValidationInfo, field_validator
from pydantic_core import PydanticCustomError

_END_AFTER = {
    "breakfast_end": "breakfast_start",
    "lunch_end": "lunch_start",
    "snack_end": "snack_start",
    "dinner_end": "dinner_start",
}


def _parse_clock(value: object) -> object:
    """Acepta HH:MM o HH:MM:SS y deja la hora en minutos."""
    if isinstance(value, time):
        return value.replace(second=0, microsecond=0)
    if not isinstance(value, str):
        return value
    text = value.strip()
    if len(text) == 5:
        text = f"{text}:00"
    if len(text) != 8 or text[2] != ":" or text[5] != ":":
        raise PydanticCustomError("time_format", "Time must be HH:MM")
    try:
        parsed = time.fromisoformat(text)
    except ValueError:
        raise PydanticCustomError("time_format", "Time must be HH:MM") from None
    return parsed.replace(second=0, microsecond=0)


class SystemSettingUpdateDTO(BaseModel):
    """Datos de edición de la configuración única del sistema.

    Acá solo forma. La fila singleton (id=1) la resuelve el servicio.
    """

    items_per_page: int = Field(ge=1, le=25)
    is_maintenance: bool
    maintenance_message: str = Field(default="", max_length=255)
    breakfast_start: time
    breakfast_end: time
    lunch_start: time
    lunch_end: time
    snack_start: time
    snack_end: time
    dinner_start: time
    dinner_end: time
    order_cutoff: time

    @field_validator("maintenance_message", mode="before")
    @classmethod
    def normalize_message(cls, value: object) -> object:
        """None o espacios → cadena vacía; recorta bordes."""
        if value is None:
            return ""
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("is_maintenance", mode="before")
    @classmethod
    def parse_is_maintenance(cls, value: object) -> object:
        """Acepta el Sí/No del select, que llega como texto."""
        if not isinstance(value, str):
            return value
        normalized = value.strip().lower()
        if normalized in {"1", "true", "si", "sí", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off"}:
            return False
        return value

    @field_validator(
        "breakfast_start",
        "breakfast_end",
        "lunch_start",
        "lunch_end",
        "snack_start",
        "snack_end",
        "dinner_start",
        "dinner_end",
        "order_cutoff",
        mode="before",
    )
    @classmethod
    def parse_clock(cls, value: object) -> object:
        """Rechaza una hora vacía o con un formato que no es HH:MM."""
        return _parse_clock(value)

    @field_validator("breakfast_end", "lunch_end", "snack_end", "dinner_end")
    @classmethod
    def end_after_start(cls, end: time, info: ValidationInfo) -> time:
        """El fin de cada comida queda después del inicio, en el mismo día."""
        field_name = info.field_name
        if field_name is None:
            return end
        start_field = _END_AFTER[field_name]
        start = info.data.get(start_field)
        if isinstance(start, time) and end <= start:
            raise PydanticCustomError("meal_window", "End must be after start")
        return end
