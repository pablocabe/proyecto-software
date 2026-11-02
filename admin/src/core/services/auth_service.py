"""Autenticación de la app privada y la API. Sin Flask."""

from core.exceptions.auth import AuthError
from core.models.user import User
from core.services.role_service import RoleService
from core.services.user_service import UserService
from core.utils.google_auth import verify_google_id_token
from core.utils.hashing import check_password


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
    def authenticate_google(token: str, client_id: str) -> User:
        """Verifica un ID token de Google y devuelve el usuario si está registrado y activo.

        Reglas de negocio (Etapa 2):
        - No crea usuarios automáticamente: busca por email en los usuarios registrados.
        - Exige que el usuario exista y esté activo (no bloqueado).

        Códigos de AuthError:
        - invalid_google_token: token inválido, expirado, emisor/audiencia erróneos o sin email verificado (401)
        - user_not_registered: el email de Google no corresponde a ningún usuario del hospital (403)
        - user_blocked: el usuario existe pero está bloqueado / inactivo (403)
        """
        try:
            payload = verify_google_id_token(token, client_id)
        except ValueError as exc:
            raise AuthError("invalid_google_token") from exc

        email = payload.get("email")
        user = UserService.find_by_email(str(email))
        if user is None:
            raise AuthError("user_not_registered")
        if not user.is_active:
            raise AuthError("user_blocked")
        return user

    @staticmethod
    def permission_names_for(user: User) -> list[str]:
        """Nombres de permisos del rol del usuario."""
        return RoleService.list_permission_names(user.role_id)

    @staticmethod
    def get_active_user(user_id: int) -> User | None:
        """Usuario activo por id, o None si no existe / está bloqueado."""
        user = UserService.find_by_id(user_id)
        if user is None or not user.is_active:
            return None
        return user
