"""Datos iniciales de la base (roles, permisos, admin, sectores).

Idempotente: se puede volver a ejecutar sin duplicar filas.
Más adelante se extiende acá con tipos de menú, etc.
"""

from sqlalchemy import select

from core.constants.roles import ROLE_ADMINISTRADOR, ROLE_NAMES
from core.database import db
from core.models.permission import Permission
from core.models.role import Role
from core.models.role_permission import RolePermission
from core.models.sector import Sector
from core.models.user import User
from core.utils.hashing import hash_password

# Permisos del módulo usuarios (enunciado §3, patrón modulo_accion).
USER_PERMISSION_NAMES = (
    "user_index",
    "user_new",
    "user_update",
    "user_destroy",
    "user_show",
)

# Sectores/servicios del enunciado [*2]. Todos, activos, para desarrollo.
_SEED_SECTOR_NAMES = (
    "Medicos Internos",
    "Medicos De Guardia (Urg).",
    "Quirofano",
    "Equipo De Guardia",
    "Intendencia",
    "Policia",
    "Mantenimiento",
    "Electricidad",
    "Conmutador",
    "Admision De Camas",
    "Prep De Materiales",
    "Laboratorio De Guardia",
    "Economia Y Gestion",
    "Hemoterapia",
    "Secretarias De Guardia Estadistica",
    "Rayos",
    "Esterilizacion",
    "Ssp",
    "Mensajeria",
    "Ate",
    "Limpieza",
    "Cefli",
    "Lavadero",
    "Salud Mental",
    "Quirofano Cardiovascular",
    "Alimentacion",
    "Direccion",
    "Deposito Central",
    "Alergia Intensiva",
    "Estadistica",
    "Neurocirugia",
    "Hermanas",
    "Residentes Jefes",
    "Niño Sano 63 Y 16",
    "Genetica Idip",
)

# Credenciales solo para desarrollo local. Cambiar en producción.
_ADMIN_EMAIL = "admin@hospital.local"
_ADMIN_PASSWORD = "adminpass"
_ADMIN_DNI = "30000001"


def _get_or_create_role(name: str) -> Role:
    role = db.session.scalar(select(Role).filter_by(name=name))
    if role is None:
        role = Role(name=name)
        db.session.add(role)
        db.session.flush()
        print(f"  + rol: {name}")
    return role


def _get_or_create_permission(name: str) -> Permission:
    permission = db.session.scalar(select(Permission).filter_by(name=name))
    if permission is None:
        permission = Permission(name=name)
        db.session.add(permission)
        db.session.flush()
        print(f"  + permiso: {name}")
    return permission


def _get_or_create_sector(name: str, description: str) -> Sector:
    sector = db.session.scalar(select(Sector).filter_by(name=name))
    if sector is None:
        sector = Sector(name=name, description=description, is_active=True)
        db.session.add(sector)
        db.session.flush()
        print(f"  + sector: {name}")
    return sector


def _ensure_role_permission(role: Role, permission: Permission) -> None:
    link = db.session.scalar(
        select(RolePermission).filter_by(
            role_id=role.id,
            permission_id=permission.id,
        )
    )
    if link is None:
        db.session.add(
            RolePermission(role_id=role.id, permission_id=permission.id)
        )
        print(f"  + {role.name} <- {permission.name}")


def seed_roles() -> dict[str, Role]:
    """Carga los cuatro roles del enunciado."""
    print("Roles...")
    return {name: _get_or_create_role(name) for name in ROLE_NAMES}


def seed_user_permissions() -> list[Permission]:
    """Carga los permisos del módulo usuarios."""
    print("Permisos de usuarios...")
    return [_get_or_create_permission(name) for name in USER_PERMISSION_NAMES]


def seed_admin_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna los permisos user_* al rol Administrador."""
    print("Permisos del Administrador...")
    admin_role = roles[ROLE_ADMINISTRADOR]
    for permission in permissions:
        _ensure_role_permission(admin_role, permission)


def seed_sectors() -> list[Sector]:
    """Instancia todos los sectores/servicios del listado [*2] del enunciado."""
    print("Sectores...")
    return [
        _get_or_create_sector(name, f"Sector/servicio: {name}")
        for name in _SEED_SECTOR_NAMES
    ]


def seed_system_admin(roles: dict[str, Role]) -> None:
    """Usuario bootstrap: rol Administrador + is_system_admin=True.

    is_system_admin no es un rol: es el flag de protección (p. ej. no bloqueable).
    El rol sigue siendo la fila 'Administrador' en roles.
    """
    print("Usuario administrador de sistema...")
    existing = db.session.scalar(select(User).filter_by(email=_ADMIN_EMAIL))
    if existing is not None:
        print(f"  = ya existe: {_ADMIN_EMAIL}")
        return

    admin = User(
        first_name="Admin",
        last_name="Sistema",
        email=_ADMIN_EMAIL,
        dni=_ADMIN_DNI,
        password_hash=hash_password(_ADMIN_PASSWORD),
        is_active=True,
        is_system_admin=True,
        role_id=roles[ROLE_ADMINISTRADOR].id,
        sector_id=None,
    )
    db.session.add(admin)
    print(f"  + {_ADMIN_EMAIL} (password: {_ADMIN_PASSWORD})")


def run() -> None:
    """Punto de entrada del seed. Extender acá futuros catálogos."""
    print("Cargando seeds...")
    roles = seed_roles()
    permissions = seed_user_permissions()
    seed_admin_permissions(roles, permissions)
    seed_sectors()
    seed_system_admin(roles)
    db.session.commit()
    print("Seeds cargados.")
