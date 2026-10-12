# src/core/services/user_service.py
from core.constants.roles import ROLE_ADMINISTRADOR, ROLE_JEFE_DE_SERVICIO
from core.models.user import User
from core.repositories.user_repository import UserRepository
from core.services.role_service import RoleService
from core.services.sector_service import SectorService
from core.services.personnel_service import PersonnelService
from core.utils.hashing import hash_password
from core.validators.user_validators import UserCreateDTO, UserFormDTO, UserUpdateDTO


class UserValidationError(Exception):
    """Errores de negocio/capa 2. `errors` es campo -> código en inglés."""

    def __init__(self, errors: dict[str, str]) -> None:
        self.errors = errors
        super().__init__(errors)


class UserNotFoundError(Exception):
    """El usuario pedido no existe."""


class UserService:
    """Lógica de negocio del módulo usuarios. Sin Flask."""

    @staticmethod
    def get(user_id: int) -> User:
        user = UserRepository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        return user

    @staticmethod
    def find_by_id(user_id: int) -> User | None:
        """Como get, pero None si no existe (p. ej. chequeo de sesión)."""
        return UserRepository.get_by_id(user_id)

    @staticmethod
    def find_by_email(email: str) -> User | None:
        """Busca por email normalizado (strip + lower)."""
        return UserRepository.get_by_email(email.strip().lower())

    @staticmethod
    def list(
        *,
        email: str | None = None,
        name: str | None = None,
        dni: str | None = None,
        is_active: bool | None = None,
        role_id: int | None = None,
        sector_id: int | None = None,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
        page: int = 1,
        per_page: int = 25,
    ) -> tuple[list[User], int]:
        return UserRepository.list_paginated(
            email=email,
            name=name,
            dni=dni,
            is_active=is_active,
            role_id=role_id,
            sector_id=sector_id,
            sort_by=sort_by,
            sort_dir=sort_dir,
            page=page,
            per_page=per_page,
        )

    @staticmethod
    def create(dto: UserCreateDTO) -> User:
        errors = UserService._validate_references(dto)
        if errors:
            raise UserValidationError(errors)

        user = User(
            first_name=dto.first_name,
            last_name=dto.last_name,
            email=dto.email,
            dni=dto.dni,
            password_hash=hash_password(dto.password),
            is_active=True,
            role_id=dto.role_id,
            sector_id=UserService._sector_for_role(dto.role_id, dto.sector_id),
        )
        user = UserRepository.save(user)
        
        PersonnelService.sync_user_as_personnel(user)
        
        return user

    @staticmethod
    def update(user_id: int, dto: UserUpdateDTO) -> User:
        user = UserRepository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()

        errors = UserService._validate_references(dto, user_id=user_id)

        if not dto.is_active and UserService._is_protected_admin(user):
            errors["is_active"] = "admin_not_blockable"

        if errors:
            raise UserValidationError(errors)

        user.first_name = dto.first_name
        user.last_name = dto.last_name
        user.email = dto.email
        user.dni = dto.dni
        user.is_active = dto.is_active
        user.role_id = dto.role_id
        user.sector_id = UserService._sector_for_role(dto.role_id, dto.sector_id)

        if dto.password is not None:
            user.password_hash = hash_password(dto.password)

        user = UserRepository.save(user)
        
        PersonnelService.sync_user_as_personnel(user)
        
        return user

    @staticmethod
    def toggle_active(user_id: int) -> bool:
        """Activa o desactiva a un usuario. Devuelve el nuevo estado is_active."""
        user = UserRepository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()

        if user.is_active and UserService._is_protected_admin(user):
            raise UserValidationError({"form": "admin_not_destroyable"})

        user.is_active = not user.is_active
        UserRepository.save(user)
        return user.is_active

    @staticmethod
    def destroy(user_id: int) -> str:
        """Desactiva al usuario. Devuelve 'deactivated'.

        Por ahora solo desactivamos: no consultamos pedidos/autorizaciones/
        entregas desde este módulo (eso sería acoplar repos ajenos).

        TODO(cuando existan los servicios de esos dominios):
            has_history = (
                OrderService.user_has_orders(user_id)
                or AuthorizationService.user_has_authorizations(user_id)
                or DeliveryService.user_has_deliveries(user_id)
            )
            if not has_history:
                UserRepository.delete(user)
                return "deleted"
            # si hay historial, seguir desactivando como abajo
        """
        user = UserRepository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()

        if UserService._is_protected_admin(user):
            raise UserValidationError({"form": "admin_not_destroyable"})

        user.is_active = False
        UserRepository.save(user)
        return "deactivated"

    @staticmethod
    def _validate_references(
        data: UserFormDTO,
        *,
        user_id: int | None = None,
    ) -> dict[str, str]:
        """Reglas que necesitan leer la base (unicidad, rol, sector).

        Devuelve campo -> código en inglés. Vacío si todo cierra.
        En update, `user_id` excluye al propio usuario de los chequeos de unicidad.
        """
        errors: dict[str, str] = {}

        existing_email = UserRepository.get_by_email(data.email)
        if existing_email is not None and existing_email.id != user_id:
            errors["email"] = "email_taken"

        existing_dni = UserRepository.get_by_dni(data.dni)
        if existing_dni is not None and existing_dni.id != user_id:
            errors["dni"] = "dni_taken"

        role = RoleService.get(data.role_id)
        if role is None:
            errors["role_id"] = "role_not_found"
            return errors

        if role.name == ROLE_JEFE_DE_SERVICIO:
            if data.sector_id is None:
                errors["sector_id"] = "sector_required"
            else:
                sector = SectorService.get(data.sector_id)
                if sector is None:
                    errors["sector_id"] = "sector_not_found"
                elif not sector.is_active:
                    errors["sector_id"] = "sector_inactive"

        return errors

    @staticmethod
    def _sector_for_role(role_id: int, sector_id: int | None) -> int | None:
        """Solo Jefe de Servicio conserva sector; el resto queda en None."""
        role = RoleService.get(role_id)
        if role is not None and role.name == ROLE_JEFE_DE_SERVICIO:
            return sector_id
        return None

    @staticmethod
    def is_protected_admin(user: User) -> bool:
        """True si no se puede bloquear ni eliminar (system admin o rol Administrador)."""
        if user.is_system_admin:
            return True
        role = RoleService.get(user.role_id)
        return role is not None and role.name == ROLE_ADMINISTRADOR

    @staticmethod
    def _is_protected_admin(user: User) -> bool:
        return UserService.is_protected_admin(user)

    @staticmethod
    def assign_sector(user_id: int, sector_id: int) -> User:
        """Asigna un usuario a un sector."""
        user = UserRepository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()

        user.sector_id = sector_id
        return UserRepository.save(user)

    @staticmethod
    def clear_sector(user_id: int) -> User:
        """Deja user.sector_id = None (saca al jefe del sector)."""
        user = UserRepository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()

        user.sector_id = None
        return UserRepository.save(user)

    @staticmethod
    def list_jefes(sector_id: int | None = None) -> list[User]:
        """Devuelve los usuarios con rol Jefe de Servicio que están libres,
        más los que ya pertenecen al sector que se está editando."""

        roles = RoleService.list_all()
        role_jefe = next((rol for rol in roles if rol.name == ROLE_JEFE_DE_SERVICIO), None)

        if not role_jefe:
            return []

        return UserRepository.list_by_role_and_sector(
            role_id=role_jefe.id,
            sector_id=sector_id
        )

    @staticmethod
    def list_jefes_for_sector_form(sector_id: int | None = None) -> list:
        """
        Devuelve usuarios activos con rol Jefe de Servicio que estén libres
        (sin sector) o que ya pertenezcan al sector que estamos editando.
        """
        roles = RoleService.list_all()
        jefe_role = next((r for r in roles if r.name == ROLE_JEFE_DE_SERVICIO), None)

        if not jefe_role:
            return []

        # Usamos tu propio método list para traer todos los jefes activos
        jefes, _ = UserService.list(
            role_id=jefe_role.id,
            is_active=True,
            per_page=1000  # Un número grande para asegurar que vengan todos
        )

        # Filtramos: solo los que no tienen sector asignado,
        # o los que ya están asignados al sector que estamos viendo/editando
        jefes_disponibles = [
            jefe for jefe in jefes
            if jefe.sector_id is None or (sector_id is not None and jefe.sector_id == sector_id)
        ]

        return jefes_disponibles
