"""Servicio de configuración del sistema."""

from core.exceptions.system_setting import SettingNotFoundError
from core.models.system_setting import SystemSetting
from core.repositories.system_setting_repository import SystemSettingRepository
from core.validators.system_setting_validator import SystemSettingUpdateDTO

_DEFAULT_ITEMS_PER_PAGE = 25
_DEFAULT_MAINTENANCE_MESSAGE = "El sitio se encuentra en mantenimiento."


class SystemSettingService:
    """Servicio de configuración del sistema. Sin Flask."""

    @staticmethod
    def get() -> SystemSetting:
        """Devuelve la configuración única o falla si falta el seed."""
        settings = SystemSettingRepository.get_settings()
        if settings is None:
            raise SettingNotFoundError()
        return settings

    @staticmethod
    def get_items_per_page() -> int:
        """Cantidad de elementos por página configurada en BD."""
        settings = SystemSettingRepository.get_settings()
        return settings.items_per_page if settings else _DEFAULT_ITEMS_PER_PAGE

    @staticmethod
    def is_maintenance() -> bool:
        """True si el sitio está deshabilitado por mantenimiento."""
        settings = SystemSettingRepository.get_settings()
        return bool(settings and settings.is_maintenance)

    @staticmethod
    def get_maintenance_message() -> str:
        """Mensaje a mostrar en modo mantenimiento (con fallback)."""
        settings = SystemSettingRepository.get_settings()
        if settings is None:
            return _DEFAULT_MAINTENANCE_MESSAGE
        message = (settings.maintenance_message or "").strip()
        return message or _DEFAULT_MAINTENANCE_MESSAGE

    @staticmethod
    def update(dto: SystemSettingUpdateDTO) -> SystemSetting:
        """Actualiza la configuración única del sistema."""
        settings = SystemSettingService.get()
        return SystemSettingRepository.update(
            settings,
            items_per_page=dto.items_per_page,
            is_maintenance=dto.is_maintenance,
            maintenance_message=dto.maintenance_message,
        )
