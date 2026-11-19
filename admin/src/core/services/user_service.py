"""Servicio de lógica de negocio de usuarios. Sin Flask."""

from core.constants.roles import ROLE_ADMINISTRADOR, ROLE_JEFE_DE_SERVICIO
from core.exceptions.user import UserNotFoundError, UserValidationError
from core.models.user import User
from core.repositories.user_repository import UserRepository
from core.services.role_service import RoleService
from core.services.sector_service import SectorService
from core.services.personnel_service import PersonnelService
from core.utils.hashing import hash_password
from core.validators.user_validators import UserCreateDTO, UserFormDTO, UserUpdateDTO


class UserService:
    """Lógica de negocio del módulo usuarios. Sin Flask."""

    @staticmethod
    def get(user_id: int) -> User:
        """Usuario por id; falla si no existe."""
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
    def find_by_dni(dni: str) -> User | None:
        """Busca un usuario por su DNI a través de su repositorio."""
        return UserRepository.get_by_dni(dni)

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
        """Lista usuarios paginados con filtros y orden."""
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
        """Crea un usuario validando reglas de negocio."""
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
            # El sector del Jefe de Servicio se asigna al editar el sector, no en el alta.
            sector_id=None,
        )
        user = UserRepository.save(user)

        PersonnelService.sync_user_as_personnel(user)

        return user

    @staticmethod
    def update(user_id: int, dto: UserUpdateDTO) -> User:
        """Actualiza un usuario validando reglas de negocio."""
        user = UserRepository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()

        errors = UserService._validate_references(dto, user_id=user_id)

        if not dto.is_active and UserService.is_protected_admin(user):
            errors["is_active"] = "admin_not_blockable"

        if errors:
            raise UserValidationError(errors)

        was_active = bool(user.is_active)
        previous_role_id = user.role_id

        user.first_name = dto.first_name
        user.last_name = dto.last_name
        user.email = dto.email
        user.dni = dto.dni
        user.is_active = dto.is_active
        user.role_id = dto.role_id
        # Sector solo vía CRUD de sectores: se conserva si sigue siendo Jefe, si no se limpia.
        user.sector_id = UserService._sector_for_role(dto.role_id, user.sector_id)

        if dto.password is not None:
            user.password_hash = hash_password(dto.password)

        # Clave, baja o cambio de rol: el JWT previo no debe servir (tampoco tras reactivar).
        if (
            dto.password is not None
            or (was_active and not dto.is_active)
            or dto.role_id != previous_role_id
        ):
            user.token_version = (user.token_version or 0) + 1

        user = UserRepository.save(user)

        PersonnelService.sync_user_as_personnel(user)

        return user

    @staticmethod
    def revoke_access_tokens(user: User) -> None:
        """Invalida todos los JWT ya emitidos para este usuario.

        Al subir token_version dejan de servir todas las sesiones abiertas
        (todas las pestañas / dispositivos), no solo la que llamó al logout.
        El próximo login recibe la versión nueva.
        """
        user.token_version = (user.token_version or 0) + 1
        UserRepository.save(user)

    @staticmethod
    def toggle_active(user_id: int) -> bool:
        """Activa o desactiva a un usuario. Devuelve el nuevo estado is_active.

        Al desactivar sube token_version para que un JWT previo no vuelva a
        servir si más adelante se reactiva al usuario.
        """
        user = UserRepository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()

        if user.is_active and UserService.is_protected_admin(user):
            raise UserValidationError({"form": "admin_not_destroyable"})

        was_active = bool(user.is_active)
        user.is_active = not user.is_active
        if was_active and not user.is_active:
            user.token_version = (user.token_version or 0) + 1
        UserRepository.save(user)
        return user.is_active

    @staticmethod
    def destroy(user_id: int) -> str:
        """Elimina físicamente al usuario si no tiene historial; si tiene historial, lo
        desactiva."""
        # Import local: esos servicios importan UserService en cabecera (ciclo).
        from core.services.order_service import OrderService
        from core.services.authorization_service import AuthorizationService
        from core.services.delivery_service import DeliveryService

        user = UserRepository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()

        if UserService.is_protected_admin(user):
            raise UserValidationError({"form": "admin_not_destroyable"})

        has_history = (
            OrderService.user_has_orders(user_id)
            or AuthorizationService.user_has_authorizations(user_id)
            or DeliveryService.user_has_deliveries(user_id)
        )
        if has_history:
            user.is_active = False
            user.token_version = (user.token_version or 0) + 1
            UserRepository.save(user)
            return "deactivated"

        UserRepository.delete(user)
        return "deleted"

    @staticmethod
    def _validate_references(
        data: UserFormDTO,
        *,
        user_id: int | None = None,
    ) -> dict[str, str]:
        """Reglas que necesitan leer la base (unicidad y rol).

        Devuelve campo -> código en inglés. Vacío si todo cierra.
        En update, `user_id` excluye al propio usuario de los chequeos de unicidad.
        El sector del Jefe no se valida acá: se asigna desde el CRUD de sectores.
        """
        errors: dict[str, str] = {}

        existing_email = UserRepository.get_by_email(data.email)
        if existing_email is not None and existing_email.id != user_id:
            errors["email"] = "email_taken"

        existing_dni = UserRepository.get_by_dni(data.dni)
        if existing_dni is not None and existing_dni.id != user_id:
            errors["dni"] = "dni_taken"

        role = RoleService.get(data.role_id)

        # El DNI tampoco puede estar en `personnel`, salvo dos casos que no duplican:
        # - la ficha ya está vinculada a este mismo usuario (edición);
        # - la ficha está suelta y el usuario es Jefe: sync_user_as_personnel la vincula.
        person = PersonnelService.find_by_dni(data.dni)
        if person is not None and "dni" not in errors:
            own_ficha = user_id is not None and person.user_id == user_id
            jefe_links_loose = (
                person.user_id is None and role is not None and role.name == ROLE_JEFE_DE_SERVICIO
            )
            if not (own_ficha or jefe_links_loose):
                errors["dni"] = "dni_taken"

        if role is None:
            errors["role_id"] = "role_not_found"
            return errors

        return errors

    @staticmethod
    def _sector_for_role(role_id: int, sector_id: int | None) -> int | None:
        """Solo Jefe de Servicio conserva sector; al cambiar de rol se limpia."""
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
    def assign_sector(user_id: int, sector_id: int) -> User:
        """Asigna un Jefe de Servicio a un sector activo."""
        user = UserRepository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()

        role = RoleService.get(user.role_id)
        if role is None or role.name != ROLE_JEFE_DE_SERVICIO:
            raise UserValidationError({"sector_id": "chief_not_jefe"})

        if not user.is_active:
            raise UserValidationError({"sector_id": "chief_inactive"})

        sector = SectorService.find_by_id(sector_id)
        if sector is None:
            raise UserValidationError({"sector_id": "sector_not_found"})
        if not sector.is_active:
            raise UserValidationError({"sector_id": "sector_inactive"})

        if user.sector_id is not None and user.sector_id != sector_id:
            raise UserValidationError({"sector_id": "chief_other_sector"})

        user.sector_id = sector_id
        user = UserRepository.save(user)
        PersonnelService.sync_user_as_personnel(user)
        return user

    @staticmethod
    def clear_sector(user_id: int) -> User:
        """Deja user.sector_id = None (saca al jefe del sector)."""
        user = UserRepository.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()

        user.sector_id = None
        user = UserRepository.save(user)
        PersonnelService.sync_user_as_personnel(user)
        return user

    @staticmethod
    def _jefe_role_id() -> int | None:
        """Id del rol Jefe de Servicio, o None si el catálogo no lo tiene."""
        roles = RoleService.list_all()
        jefe = next((r for r in roles if r.name == ROLE_JEFE_DE_SERVICIO), None)
        return jefe.id if jefe else None

    @staticmethod
    def list_active_jefes() -> list[User]:
        """Todos los jefes activos (alta/edición de sector: candidatos a asignar)."""
        jefe_role_id = UserService._jefe_role_id()
        if jefe_role_id is None:
            return []
        jefes, _ = UserService.list(
            role_id=jefe_role_id,
            is_active=True,
            per_page=1000,
        )
        return jefes

    @staticmethod
    def list_assigned_jefes() -> list[User]:
        """Jefes con sector asignado (activos o bloqueados).

        Para el filtro «Jefe de Servicio asignado» del listado de sectores.
        No incluye libres: filtrar por un jefe sin sector no tiene sentido.
        """
        jefe_role_id = UserService._jefe_role_id()
        if jefe_role_id is None:
            return []
        jefes, _ = UserService.list(
            role_id=jefe_role_id,
            is_active=None,
            per_page=1000,
        )
        asignados = [jefe for jefe in jefes if jefe.sector_id is not None]
        asignados.sort(key=lambda j: (j.last_name.lower(), j.first_name.lower()))
        return asignados

    @staticmethod
    def list_jefes_for_sector_form(sector_id: int | None = None) -> list[User]:
        """Jefes activos libres (sin sector) o ya asignados al sector en edición."""
        jefes = UserService.list_active_jefes()
        return [
            jefe
            for jefe in jefes
            if jefe.sector_id is None or (sector_id is not None and jefe.sector_id == sector_id)
        ]
