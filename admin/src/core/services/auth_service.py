"""Autenticación de la app privada. Sin Flask."""

from core.models.user import User
from core.services.role_service import RoleService
from core.services.user_service import UserService
from core.utils.hashing import check_password


class AuthError(Exception):
    """Fallo de autenticación. `code` en inglés para traducir en la capa web."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class AuthService:
    """Valida credenciales y arma datos de sesión.

    Usuarios → UserService; permisos del rol → RoleService.
    """

    @staticmethod
    def authenticate(email: str, password: str) -> User:
        """Devuelve el usuario si email/password son válidos y no está bloqueado.

        Códigos:
        - invalid_credentials: email inexistente o password incorrecta
        - user_blocked: usuario inactivo
        """
        user = UserService.find_by_email(email)
        if user is None or not check_password(password, user.password_hash):
            raise AuthError("invalid_credentials")
        if not user.is_active:
            raise AuthError("user_blocked")
        return user

    @staticmethod
    def permission_names_for(user: User) -> list[str]:
        return RoleService.list_permission_names(user.role_id)

    @staticmethod
    def get_active_user(user_id: int) -> User | None:
        """Usuario activo por id, o None si no existe / está bloqueado."""
        user = UserService.find_by_id(user_id)
        if user is None or not user.is_active:
            return None
        return user
