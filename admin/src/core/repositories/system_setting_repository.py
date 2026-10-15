"""Repositorio de acceso a datos de la configuración del sistema."""

from core.database import db
from core.models.system_setting import SystemSetting


class SystemSettingRepository:
    """Acceso a BD de la configuración del sistema."""

    @staticmethod
    def get_settings() -> SystemSetting | None:
        """Devuelve el único registro de configuración (id=1)."""
        return db.session.get(SystemSetting, 1)

    @staticmethod
    def update(
        settings: SystemSetting,
        *,
        items_per_page: int,
        is_maintenance: bool,
        maintenance_message: str,
    ) -> SystemSetting:
        """Persiste los campos editables de la fila singleton."""
        settings.items_per_page = items_per_page
        settings.is_maintenance = is_maintenance
        settings.maintenance_message = maintenance_message
        db.session.add(settings)
        db.session.commit()
        db.session.refresh(settings)
        return settings
