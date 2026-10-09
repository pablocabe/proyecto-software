from core.repositories.system_setting_repository import SystemSettingRepository

class SystemSettingService:
    """Servicio de configuración del sistema."""

    @staticmethod
    def get_items_per_page() -> int:
        """Devuelve la cantidad de elementos por página configurada en BD."""
        settings = SystemSettingRepository.get_settings()
        return settings.items_per_page if settings else 25

