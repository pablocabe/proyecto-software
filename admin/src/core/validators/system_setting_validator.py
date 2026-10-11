"""DTO de ajustes del sistema (enunciado §8)."""

from pydantic import BaseModel, Field, field_validator


class SystemSettingUpdateDTO(BaseModel):
    """Datos de edición de la configuración única del sistema.

    Acá solo forma. La fila singleton (id=1) la resuelve el servicio.
    """

    items_per_page: int = Field(ge=1, le=25)
    is_maintenance: bool
    maintenance_message: str = Field(default="", max_length=255)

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
