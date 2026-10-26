"""Repositorio de acceso a datos de la configuración del sistema."""

from datetime import time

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
        breakfast_start: time,
        breakfast_end: time,
        lunch_start: time,
        lunch_end: time,
        snack_start: time,
        snack_end: time,
        dinner_start: time,
        dinner_end: time,
        order_cutoff: time,
    ) -> SystemSetting:
        """Persiste los campos editables de la fila singleton."""
        settings.items_per_page = items_per_page
        settings.is_maintenance = is_maintenance
        settings.maintenance_message = maintenance_message
        settings.breakfast_start = breakfast_start
        settings.breakfast_end = breakfast_end
        settings.lunch_start = lunch_start
        settings.lunch_end = lunch_end
        settings.snack_start = snack_start
        settings.snack_end = snack_end
        settings.dinner_start = dinner_start
        settings.dinner_end = dinner_end
        settings.order_cutoff = order_cutoff
        db.session.add(settings)
        db.session.commit()
        db.session.refresh(settings)
        return settings
