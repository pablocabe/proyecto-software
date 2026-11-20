"""Servicio de configuración del sistema."""

from core.constants.meal_hours import MEAL_WINDOW_DEFAULTS
from core.exceptions.system_setting import SettingNotFoundError
from core.models.system_setting import SystemSetting
from core.repositories.system_setting_repository import SystemSettingRepository
from core.services.meal_type_service import MealTypeService
from core.utils.dates import format_clock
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
    def _resolved_maintenance_message(settings: SystemSetting | None) -> str:
        """Mensaje de mantenimiento con el mismo fallback que el 503."""
        if settings is None:
            return _DEFAULT_MAINTENANCE_MESSAGE
        message = (settings.maintenance_message or "").strip()
        return message or _DEFAULT_MAINTENANCE_MESSAGE

    @staticmethod
    def get_maintenance_message() -> str:
        """Mensaje a mostrar en modo mantenimiento (con fallback)."""
        return SystemSettingService._resolved_maintenance_message(
            SystemSettingRepository.get_settings()
        )

    @staticmethod
    def update(dto: SystemSettingUpdateDTO) -> SystemSetting:
        """Actualiza la configuración única del sistema."""
        settings = SystemSettingService.get()
        return SystemSettingRepository.update(
            settings,
            items_per_page=dto.items_per_page,
            is_maintenance=dto.is_maintenance,
            maintenance_message=dto.maintenance_message,
            breakfast_start=dto.breakfast_start,
            breakfast_end=dto.breakfast_end,
            lunch_start=dto.lunch_start,
            lunch_end=dto.lunch_end,
            snack_start=dto.snack_start,
            snack_end=dto.snack_end,
            dinner_start=dto.dinner_start,
            dinner_end=dto.dinner_end,
            order_cutoff=dto.order_cutoff,
        )

    @staticmethod
    def configuration_payload(settings: SystemSetting) -> dict:
        """Salida de GET /api/configuration, con horarios en HH:MM.

        El nombre sale del catálogo de comidas. Si falta una fila, queda el
        nombre del default para no ocultar el horario.
        """
        names = {meal.id: meal.type for meal in MealTypeService.list_all()}
        meal_hours = []
        for window in MEAL_WINDOW_DEFAULTS:
            meal_hours.append(
                {
                    "id": window.meal_type_id,
                    "name": names.get(window.meal_type_id, window.name),
                    "start": format_clock(getattr(settings, f"{window.key}_start")),
                    "end": format_clock(getattr(settings, f"{window.key}_end")),
                }
            )
        return {
            "items_per_page": settings.items_per_page,
            "is_maintenance": settings.is_maintenance,
            "maintenance_message": SystemSettingService._resolved_maintenance_message(
                settings
            ),
            "order_cutoff": format_clock(settings.order_cutoff),
            "meal_hours": meal_hours,
        }
