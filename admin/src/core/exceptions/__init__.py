"""Excepciones centralizadas del sistema."""

from core.exceptions.auth import AuthError
from core.exceptions.authorization import (
    AuthorizationBadRequestError,
    AuthorizationConflictError,
    AuthorizationForbiddenError,
    AuthorizationNotFoundError,
    AuthorizationValidationError,
)
from core.exceptions.base import (
    AppException,
    ConflictError,
    ForbiddenError,
    NotFoundError,
    ValidationError,
)
from core.exceptions.delivery import (
    DeliveryBadRequestError,
    DeliveryConflictError,
    DeliveryForbiddenError,
    DeliveryNotFoundError,
    DeliveryValidationError,
)
from core.exceptions.order import (
    OrderBadRequestError,
    OrderConflictError,
    OrderCutoffError,
    OrderForbiddenError,
    OrderNotFoundError,
    OrderValidationError,
)
from core.exceptions.personnel import (
    PersonnelForbiddenError,
    PersonnelNotFoundError,
    PersonnelValidationError,
)
from core.exceptions.quota import (
    QuotaForbiddenError,
    QuotaNotFoundError,
    QuotaValidationError,
)
from core.exceptions.sector import SectorNotFoundError, SectorValidationError
from core.exceptions.system_setting import SettingNotFoundError
from core.exceptions.user import UserNotFoundError, UserValidationError

__all__ = [
    "AppException",
    "ValidationError",
    "NotFoundError",
    "ConflictError",
    "ForbiddenError",
    "AuthError",
    "AuthorizationValidationError",
    "AuthorizationBadRequestError",
    "AuthorizationNotFoundError",
    "AuthorizationConflictError",
    "AuthorizationForbiddenError",
    "DeliveryValidationError",
    "DeliveryBadRequestError",
    "DeliveryNotFoundError",
    "DeliveryConflictError",
    "DeliveryForbiddenError",
    "OrderValidationError",
    "OrderBadRequestError",
    "OrderNotFoundError",
    "OrderConflictError",
    "OrderForbiddenError",
    "OrderCutoffError",
    "PersonnelValidationError",
    "PersonnelNotFoundError",
    "PersonnelForbiddenError",
    "QuotaValidationError",
    "QuotaNotFoundError",
    "QuotaForbiddenError",
    "SectorValidationError",
    "SectorNotFoundError",
    "SettingNotFoundError",
    "UserValidationError",
    "UserNotFoundError",
]
