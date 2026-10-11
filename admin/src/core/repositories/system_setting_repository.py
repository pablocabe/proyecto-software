from core.database import db
from core.models.system_setting import SystemSetting

class SystemSettingRepository:
    """Acceso a BD de la configuración del sistema."""

    @staticmethod
    def get_settings() -> SystemSetting | None:
        """Devuelve el único registro de configuración (id=1)."""
        return db.session.get(SystemSetting, 1)

