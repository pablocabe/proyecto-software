"""Datos iniciales de la base (roles, permisos, admin, sectores, catálogos, ajustes).

Idempotente: se puede volver a ejecutar sin duplicar filas.

Credenciales del admin bootstrap (solo al crear, no al re-ejecutar):
  ADMIN_EMAIL, ADMIN_PASSWORD, ADMIN_DNI (variables de entorno).
  Si no están, se usan defaults locales de desarrollo.
"""

from datetime import date
import os

from sqlalchemy import select

from core.constants.meal_hours import DEFAULT_ORDER_CUTOFF, MEAL_WINDOW_DEFAULTS
from core.constants.menu_types import MENU_TYPE_NAMES
from core.constants.personnel_types import PERSONNEL_TYPE_NAMES
from core.constants.roles import (
    ROLE_ADMINISTRADOR,
    ROLE_JEFE_DE_SERVICIO,
    ROLE_NAMES,
    ROLE_SECTOR_COMEDOR,
    ROLE_SERVICIO_ALIMENTACION,
)
from core.database import db
from core.models.menu_type import MenuType
from core.models.order import Order
from core.models.permission import Permission
from core.models.personnel import Personnel
from core.models.personnel_type import PersonnelType
from core.models.meal_type import MealType
from core.models.request_detail import RequestDetail
from core.models.role import Role
from core.models.role_permission import RolePermission
from core.models.sector import Sector
from core.models.system_setting import SystemSetting
from core.models.user import User
from core.services.personnel_service import PersonnelService
from core.utils.hashing import hash_password

# Defaults del enunciado §8 (ajustes) / tope de paginación §3.
_DEFAULT_ITEMS_PER_PAGE = 25
_DEFAULT_MAINTENANCE_MESSAGE = ""

# Permisos del módulo usuarios (enunciado §3, patrón modulo_accion).
USER_PERMISSION_NAMES = (
    "user_index",
    "user_new",
    "user_update",
    "user_destroy",
    "user_show",
)

# Permisos del módulo personal (enunciado §6, mismo patrón).
PERSONNEL_PERMISSION_NAMES = (
    "personnel_index",
    "personnel_new",
    "personnel_update",
    "personnel_destroy",
    "personnel_show",
)

# Permisos del módulo sectores (enunciado §5, mismo patrón).
SECTOR_PERMISSION_NAMES = (
    "sector_index",
    "sector_new",
    "sector_update",
    "sector_destroy",
    "sector_show",
)

# Permisos del módulo pedidos (orders)
ORDER_PERMISSION_NAMES = (
    "order_index",
    "order_new",
    "order_update",
    "order_destroy",
    "order_show",
)

# Permisos del módulo autorizaciones (authorizations)
AUTHORIZATION_PERMISSION_NAMES = (
    "authorization_index",
    "authorization_show",
    "authorization_update",
    "authorization_reject",
)
# Permisos del módulo cupos
QUOTA_PERMISSION_NAMES = (
    "quota_index",
    "quota_new",
    "quota_update",
    "quota_destroy",
    "quota_show",
)

# Permisos del módulo ajustes (enunciado §8). Solo Admin modifica.
SETTING_PERMISSION_NAMES = (
    "setting_show",
    "setting_update",
)

# Lectura de catálogos fijos (tipos de menú, personal y comida).
CATALOG_PERMISSION_NAMES = ("catalog_index",)

# Entregas registradas por el Sector Comedor.
DELIVERY_PERMISSION_NAMES = (
    "delivery_index",
    "delivery_show",
    "delivery_new",
)

# Consulta de comidas ya autorizadas (Comedor y Alimentación).
AUTHORIZED_MEAL_PERMISSION_NAMES = (
    "authorized_meal_index",
    "authorized_meal_show",
)

# Resúmenes que no comparten público con la ruta operativa.
SUMMARY_PERMISSION_NAMES = (
    "summary_request_index",
    "summary_delivery_index",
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
    "Residentes",
    "Residentes Jefes",
    "Niño Sano 63 Y 16",
    "Genetica Idip",
)

# Jefes de Servicio de prueba: (nombre, apellido, email, dni).
# Algunos sectores con 0 (no listados), 1, 2 o 3 jefes. El resto queda sin jefe.
# Password de todos: "password".
_SEED_SECTOR_CHIEFS: dict[str, tuple[tuple[str, str, str, str], ...]] = {
    # 2 jefes (incluye el histórico jefe@hospital.local usado en pedidos de prueba)
    "Medicos Internos": (
        ("Jefe", "Prueba", "jefe@hospital.local", "30000002"),
        ("Laura", "Fernandez", "jefe.medicos2@hospital.local", "30000010"),
    ),
    # 1 jefe
    "Quirofano": (("Pedro", "Suarez", "jefe.quirofano@hospital.local", "30000011"),),
    # 3 jefes
    "Hemoterapia": (
        ("Marta", "Diaz", "jefe.hemo1@hospital.local", "30000012"),
        ("Diego", "Ruiz", "jefe.hemo2@hospital.local", "30000013"),
        ("Sofia", "Castro", "jefe.hemo3@hospital.local", "30000014"),
    ),
    # 1 jefe
    "Rayos": (("Andres", "Vega", "jefe.rayos@hospital.local", "30000015"),),
    # 2 jefes
    "Laboratorio De Guardia": (
        ("Elena", "Morales", "jefe.lab1@hospital.local", "30000016"),
        ("Hugo", "Paz", "jefe.lab2@hospital.local", "30000017"),
    ),
    # 1 jefe
    "Neurocirugia": (("Valeria", "Nieto", "jefe.neuro@hospital.local", "30000018"),),
    # 2 jefes
    "Salud Mental": (
        ("Julian", "Acosta", "jefe.sm1@hospital.local", "30000019"),
        ("Camila", "Rios", "jefe.sm2@hospital.local", "30000020"),
    ),
    # 1 jefe
    "Direccion": (("Gabriel", "Ortiz", "jefe.direccion@hospital.local", "30000021"),),
    # 3 jefes
    "Quirofano Cardiovascular": (
        ("Irene", "Blanco", "jefe.qcv1@hospital.local", "30000022"),
        ("Fabian", "Cabrera", "jefe.qcv2@hospital.local", "30000023"),
        ("Nora", "Gimenez", "jefe.qcv3@hospital.local", "30000024"),
    ),
    # 0 jefes a propósito (sectores del seed sin entrada acá, p. ej. Intendencia, Policia)
}

# Jefes activos sin sector: útiles para probar la asignación desde el ABM de sectores.
_SEED_FREE_JEFES: tuple[tuple[str, str, str, str], ...] = (
    ("Clara", "Mendez", "jefe.libre1@hospital.local", "30000040"),
    ("Roberto", "Sosa", "jefe.libre2@hospital.local", "30000041"),
)

# Defaults solo para desarrollo local. En producción: ADMIN_EMAIL / ADMIN_PASSWORD.
_DEFAULT_ADMIN_EMAIL = "admin@hospital.local"
_DEFAULT_ADMIN_PASSWORD = "adminpass"
_DEFAULT_ADMIN_DNI = "30000001"


def _log(msg: str) -> None:
    """Imprime mensajes de seed con vaciado inmediato de buffer para evitar truncamiento en logs."""
    print(msg, flush=True)


def _get_or_create_role(name: str) -> Role:
    """Obtiene un rol por nombre o lo crea si no existe (idempotente)."""
    role = db.session.scalar(select(Role).filter_by(name=name))
    if role is None:
        role = Role(name=name)
        db.session.add(role)
        db.session.flush()
        _log(f"  + rol: {name}")
    return role


def _get_or_create_permission(name: str) -> Permission:
    """Obtiene un permiso por nombre o lo crea si no existe (idempotente)."""
    permission = db.session.scalar(select(Permission).filter_by(name=name))
    if permission is None:
        permission = Permission(name=name)
        db.session.add(permission)
        db.session.flush()
        _log(f"  + permiso: {name}")
    return permission


def _get_or_create_sector(name: str, description: str) -> Sector:
    """Obtiene un sector por nombre o lo crea activo con descripción."""
    sector = db.session.scalar(select(Sector).filter_by(name=name))
    if sector is None:
        sector = Sector(name=name, description=description, is_active=True)
        db.session.add(sector)
        db.session.flush()
        _log(f"  + sector: {name}")
    return sector


def _get_or_create_personnel_type(name: str) -> PersonnelType:
    """Obtiene un tipo de personal por nombre o lo crea si no existe."""
    row = db.session.scalar(select(PersonnelType).filter_by(name=name))
    if row is None:
        row = PersonnelType(name=name)
        db.session.add(row)
        db.session.flush()
        _log(f"  + tipo de personal: {name}")
    return row


def _get_or_create_menu_type(name: str) -> MenuType:
    """Obtiene un tipo de menú por nombre o lo crea si no existe."""
    row = db.session.scalar(select(MenuType).filter_by(name=name))
    if row is None:
        row = MenuType(name=name)
        db.session.add(row)
        db.session.flush()
        _log(f"  + tipo de menú: {name}")
    return row


def _ensure_role_permission(role: Role, permission: Permission) -> None:
    """Asocia un permiso al rol si el vínculo aún no existe."""
    link = db.session.scalar(
        select(RolePermission).filter_by(
            role_id=role.id,
            permission_id=permission.id,
        )
    )
    if link is None:
        db.session.add(RolePermission(role_id=role.id, permission_id=permission.id))
        _log(f"  + {role.name} <- {permission.name}")


def _drop_role_permission(role: Role, permission: Permission) -> None:
    """Quita un permiso que un seed anterior asignó de más. Idempotente."""
    link = db.session.scalar(
        select(RolePermission).filter_by(
            role_id=role.id,
            permission_id=permission.id,
        )
    )
    if link is not None:
        db.session.delete(link)
        _log(f"  - {role.name} <- {permission.name}")


def seed_roles() -> dict[str, Role]:
    """Carga los cuatro roles del enunciado."""
    _log("Roles...")
    return {name: _get_or_create_role(name) for name in ROLE_NAMES}


def seed_user_permissions() -> list[Permission]:
    """Carga los permisos del módulo usuarios."""
    _log("Permisos de usuarios...")
    return [_get_or_create_permission(name) for name in USER_PERMISSION_NAMES]


def seed_personnel_permissions() -> list[Permission]:
    """Carga los permisos del módulo personal (no los asigna a roles)."""
    _log("Permisos de personal...")
    return [_get_or_create_permission(name) for name in PERSONNEL_PERMISSION_NAMES]


def seed_sector_permissions() -> list[Permission]:
    """Carga los permisos del módulo sectores (no los asigna a roles)."""
    _log("Permisos de sectores...")
    return [_get_or_create_permission(name) for name in SECTOR_PERMISSION_NAMES]


def seed_order_permissions() -> list[Permission]:
    """Carga los permisos del módulo pedidos (no los asigna a roles)."""
    _log("Permisos de pedidos...")
    return [_get_or_create_permission(name) for name in ORDER_PERMISSION_NAMES]


def seed_quota_permissions() -> list[Permission]:
    """Carga los permisos del módulo cupos."""
    _log("Permisos de cupos...")
    return [_get_or_create_permission(name) for name in QUOTA_PERMISSION_NAMES]


def seed_setting_permissions() -> list[Permission]:
    """Carga los permisos del módulo ajustes (no los asigna a roles)."""
    _log("Permisos de ajustes...")
    return [_get_or_create_permission(name) for name in SETTING_PERMISSION_NAMES]


def seed_authorization_permissions() -> list[Permission]:
    """Carga los permisos del módulo autorizaciones."""
    _log("Permisos de autorizaciones...")
    return [_get_or_create_permission(name) for name in AUTHORIZATION_PERMISSION_NAMES]


def seed_catalog_permissions() -> list[Permission]:
    """Carga el permiso de lectura de catálogos fijos."""
    _log("Permisos de catálogos...")
    return [_get_or_create_permission(name) for name in CATALOG_PERMISSION_NAMES]


def seed_delivery_permissions() -> list[Permission]:
    """Carga los permisos del módulo entregas."""
    _log("Permisos de entregas...")
    return [_get_or_create_permission(name) for name in DELIVERY_PERMISSION_NAMES]


def seed_authorized_meal_permissions() -> list[Permission]:
    """Carga los permisos de consulta de comidas autorizadas."""
    _log("Permisos de comidas autorizadas...")
    return [_get_or_create_permission(name) for name in AUTHORIZED_MEAL_PERMISSION_NAMES]


def seed_summary_permissions() -> list[Permission]:
    """Carga los permisos de los resúmenes con público propio."""
    _log("Permisos de resúmenes...")
    return [_get_or_create_permission(name) for name in SUMMARY_PERMISSION_NAMES]


def seed_admin_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna permisos al rol Administrador (user_*, sector_*, etc.)."""
    _log("Permisos del Administrador...")
    admin_role = roles[ROLE_ADMINISTRADOR]
    for permission in permissions:
        _ensure_role_permission(admin_role, permission)


def seed_personnel_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna personnel_* a Jefe y Alimentación.

    El Administrador ya los recibe en seed_admin_permissions.
    Comedor solo recibe personnel_show: consulta por la API y no abre el
    módulo privado, que mira personnel_index.
    """
    _log("Permisos de personal por rol...")
    role_names = (
        ROLE_JEFE_DE_SERVICIO,
        ROLE_SERVICIO_ALIMENTACION,
    )
    for role_name in role_names:
        role = roles[role_name]
        for permission in permissions:
            _ensure_role_permission(role, permission)

    comedor_role = roles[ROLE_SECTOR_COMEDOR]
    for permission in permissions:
        if permission.name == "personnel_show":
            _ensure_role_permission(comedor_role, permission)


def seed_sector_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Lectura de sectores por la API: sector_show.

    Alimentación y Comedor consultan el listado. El Jefe no: su sector
    sale de /api/auth/me. sector_index queda en el Administrador, que es
    quien ve el módulo privado.
    """
    _log("Permisos de sectores por rol...")
    jefe_role = roles[ROLE_JEFE_DE_SERVICIO]
    alimentacion_role = roles[ROLE_SERVICIO_ALIMENTACION]
    comedor_role = roles[ROLE_SECTOR_COMEDOR]
    for permission in permissions:
        if permission.name in ("sector_index", "sector_show"):
            _drop_role_permission(jefe_role, permission)
        if permission.name == "sector_show":
            _ensure_role_permission(alimentacion_role, permission)
            _ensure_role_permission(comedor_role, permission)


def seed_order_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Los pedidos de la API son del Jefe. Alimentación los ve por autorizaciones."""
    _log("Permisos de pedidos por rol...")
    jefe_role = roles[ROLE_JEFE_DE_SERVICIO]
    alimentacion_role = roles[ROLE_SERVICIO_ALIMENTACION]

    for permission in permissions:
        _ensure_role_permission(jefe_role, permission)
        if permission.name in ("order_index", "order_show", "order_update"):
            _drop_role_permission(alimentacion_role, permission)


def seed_authorization_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna permisos de autorizaciones al Servicio de Alimentación."""
    _log("Permisos de autorizaciones por rol...")
    alimentacion_role = roles[ROLE_SERVICIO_ALIMENTACION]
    for permission in permissions:
        _ensure_role_permission(alimentacion_role, permission)


def seed_quota_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna los permisos del módulo cupos según el rol."""
    _log("Permisos de cupos por rol...")

    alimentacion_role = roles[ROLE_SERVICIO_ALIMENTACION]
    jefe_role = roles[ROLE_JEFE_DE_SERVICIO]
    comedor_role = roles[ROLE_SECTOR_COMEDOR]

    for permission in permissions:
        # Alimentación puede gestionar todos los cupos
        _ensure_role_permission(alimentacion_role, permission)

        # Jefe de Servicio solo puede consultar
        if permission.name in ("quota_index", "quota_show"):
            _ensure_role_permission(jefe_role, permission)

        # Sector Comedor solo puede consultar
        if permission.name in ("quota_index", "quota_show"):
            _ensure_role_permission(comedor_role, permission)


def seed_catalog_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna catalog_index a los tres roles operativos.

    El Administrador ya lo recibe en seed_admin_permissions.
    """
    _log("Permisos de catálogos por rol...")
    role_names = (
        ROLE_JEFE_DE_SERVICIO,
        ROLE_SERVICIO_ALIMENTACION,
        ROLE_SECTOR_COMEDOR,
    )
    for role_name in role_names:
        role = roles[role_name]
        for permission in permissions:
            _ensure_role_permission(role, permission)


def seed_delivery_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Comedor lee y registra entregas. Alimentación solo lee."""
    _log("Permisos de entregas por rol...")
    alimentacion_role = roles[ROLE_SERVICIO_ALIMENTACION]
    comedor_role = roles[ROLE_SECTOR_COMEDOR]
    for permission in permissions:
        if permission.name in ("delivery_index", "delivery_show"):
            _ensure_role_permission(alimentacion_role, permission)
        _ensure_role_permission(comedor_role, permission)


def seed_summary_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Pedidos: Jefe y Alimentación. Entregas: solo Alimentación."""
    _log("Permisos de resúmenes por rol...")
    jefe_role = roles[ROLE_JEFE_DE_SERVICIO]
    alimentacion_role = roles[ROLE_SERVICIO_ALIMENTACION]
    for permission in permissions:
        if permission.name == "summary_request_index":
            _ensure_role_permission(jefe_role, permission)
            _ensure_role_permission(alimentacion_role, permission)
        if permission.name == "summary_delivery_index":
            _ensure_role_permission(alimentacion_role, permission)


def seed_authorized_meal_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Comedor y Alimentación consultan las comidas ya autorizadas."""
    _log("Permisos de comidas autorizadas por rol...")
    for role_name in (ROLE_SERVICIO_ALIMENTACION, ROLE_SECTOR_COMEDOR):
        role = roles[role_name]
        for permission in permissions:
            _ensure_role_permission(role, permission)


def seed_sectors() -> list[Sector]:
    """Instancia todos los sectores/servicios del listado [*2] del enunciado."""
    _log("Sectores...")
    return [_get_or_create_sector(name, f"Sector/servicio: {name}") for name in _SEED_SECTOR_NAMES]


def seed_personnel_types() -> list[PersonnelType]:
    """Catálogo de tipos de personal (enunciado [*1])."""
    _log("Tipos de personal...")
    return [_get_or_create_personnel_type(name) for name in PERSONNEL_TYPE_NAMES]


def seed_menu_types() -> list[MenuType]:
    """Catálogo de tipos de menú (enunciado [*3])."""
    _log("Tipos de menú...")
    return [_get_or_create_menu_type(name) for name in MENU_TYPE_NAMES]


def seed_meal_types() -> list[MealType]:
    """Catálogo de tipos de comida."""
    _log("Tipos de comida...")
    meals = [
        (1, "Desayuno"),
        (2, "Almuerzo"),
        (3, "Merienda"),
        (4, "Cena"),
    ]
    results = []
    for m_id, name in meals:
        row = db.session.scalar(select(MealType).filter_by(id=m_id))
        if row is None:
            row = MealType(id=m_id, type=name)
            db.session.add(row)
            db.session.flush()
            _log(f"  + comida: {name}")
        results.append(row)
    return results


def seed_system_settings() -> SystemSetting:
    """Fila única de ajustes del sistema (enunciado §8).

    id=1 fijo (CheckConstraint singleton). Si ya existe, no la modifica.
    """
    _log("Ajustes del sistema...")
    existing = db.session.get(SystemSetting, 1)
    if existing is not None:
        _log("  = ya existe: system_settings id=1")
        return existing

    hours = {window.key: window for window in MEAL_WINDOW_DEFAULTS}
    settings = SystemSetting(
        id=1,
        items_per_page=_DEFAULT_ITEMS_PER_PAGE,
        is_maintenance=False,
        maintenance_message=_DEFAULT_MAINTENANCE_MESSAGE,
        breakfast_start=hours["breakfast"].start,
        breakfast_end=hours["breakfast"].end,
        lunch_start=hours["lunch"].start,
        lunch_end=hours["lunch"].end,
        snack_start=hours["snack"].start,
        snack_end=hours["snack"].end,
        dinner_start=hours["dinner"].start,
        dinner_end=hours["dinner"].end,
        order_cutoff=DEFAULT_ORDER_CUTOFF,
    )
    db.session.add(settings)
    db.session.flush()
    _log(
        f"  + items_per_page={_DEFAULT_ITEMS_PER_PAGE}, "
        f"is_maintenance=False, horarios de comida y corte "
        f"{DEFAULT_ORDER_CUTOFF.strftime('%H:%M')}"
    )
    return settings


def seed_system_admin(
    roles: dict[str, Role],
    *,
    email: str | None = None,
    password: str | None = None,
    dni: str | None = None,
) -> None:
    """Usuario bootstrap: rol Administrador + is_system_admin=True.

    is_system_admin no es un rol: es el flag de protección (p. ej. no bloqueable).
    El rol sigue siendo la fila 'Administrador' en roles.

    Si el usuario ya existe, no toca la password (idempotente).
    Nunca imprime la contraseña.
    """
    email = (email or os.environ.get("ADMIN_EMAIL", _DEFAULT_ADMIN_EMAIL)).strip().lower()
    password = password or os.environ.get("ADMIN_PASSWORD", _DEFAULT_ADMIN_PASSWORD)
    dni = (dni or os.environ.get("ADMIN_DNI", _DEFAULT_ADMIN_DNI)).strip()

    _log("Usuario administrador de sistema...")
    existing = db.session.scalar(select(User).filter_by(email=email))
    if existing is None:
        existing = db.session.scalar(select(User).filter_by(dni=dni))

    if existing is not None:
        _log(f"  = ya existe: {existing.email}")
        existing.is_system_admin = True
        existing.is_active = True
        existing.role_id = roles[ROLE_ADMINISTRADOR].id
        db.session.flush()
        return

    admin = User(
        first_name="Admin",
        last_name="Sistema",
        email=email,
        dni=dni,
        password_hash=hash_password(password),
        is_active=True,
        is_system_admin=True,
        role_id=roles[ROLE_ADMINISTRADOR].id,
        sector_id=None,
    )
    db.session.add(admin)
    db.session.flush()
    _log(f"  + {email}")


def _ensure_test_user(
    *,
    email: str,
    password: str,
    first_name: str,
    last_name: str,
    dni: str,
    role: Role,
    sector_id: int | None = None,
) -> User:
    """Crea un usuario de prueba si no existe (idempotente; no toca password)."""
    email = email.strip().lower()
    dni = dni.strip()

    # Buscar por email o por DNI para evitar UniqueViolation
    existing = db.session.scalar(select(User).filter_by(email=email))
    if existing is None:
        existing = db.session.scalar(select(User).filter_by(dni=dni))

    if existing is not None:
        _log(f"  = ya existe: {existing.email}")
        updated = False
        if existing.role_id != role.id:
            existing.role_id = role.id
            updated = True
        if not existing.is_active:
            existing.is_active = True
            updated = True
        if sector_id is not None and existing.sector_id != sector_id:
            if existing.sector_id is None:
                existing.sector_id = sector_id
                updated = True
        if updated:
            db.session.flush()
        return existing

    user = User(
        first_name=first_name,
        last_name=last_name,
        email=email,
        dni=dni,
        password_hash=hash_password(password),
        is_active=True,
        is_system_admin=False,
        role_id=role.id,
        sector_id=sector_id,
    )
    db.session.add(user)
    db.session.flush()
    _log(f"  + {email}")
    return user


def _ensure_jefe(
    *,
    first_name: str,
    last_name: str,
    email: str,
    dni: str,
    role: Role,
    sector: Sector | None,
) -> User:
    """Crea o reutiliza un Jefe de Servicio y lo deja en el sector indicado (o libre)."""
    sector_id = sector.id if sector is not None else None
    user = _ensure_test_user(
        email=email,
        password="password",
        first_name=first_name,
        last_name=last_name,
        dni=dni,
        role=role,
        sector_id=sector_id,
    )
    # Re-seed: alinear sector si estaba libre o debe quedar libre.
    if user.sector_id != sector_id:
        if user.sector_id is None or sector_id is None:
            user.sector_id = sector_id
            db.session.flush()
    if user.role_id != role.id:
        user.role_id = role.id
        db.session.flush()
    try:
        PersonnelService.sync_user_as_personnel(user)
    except Exception as exc:
        _log(f"  ! aviso sincronización personal ({email}): {exc}")
    return user


def seed_sector_chiefs(roles: dict[str, Role]) -> None:
    """Asigna Jefes de Servicio a algunos sectores (0 / 1 / 2 / 3) y deja libres otros."""
    _log("Jefes de Servicio por sector...")
    role = roles[ROLE_JEFE_DE_SERVICIO]

    for sector_name, chiefs in _SEED_SECTOR_CHIEFS.items():
        sector = db.session.scalar(select(Sector).filter_by(name=sector_name))
        if sector is None:
            sector = db.session.scalar(select(Sector).where(Sector.name.ilike(sector_name)))
        if sector is None:
            _log(f"  ! sector no encontrado, se omite: {sector_name}")
            continue
        chiefs_count = 0
        for first_name, last_name, email, dni in chiefs:
            try:
                _ensure_jefe(
                    first_name=first_name,
                    last_name=last_name,
                    email=email,
                    dni=dni,
                    role=role,
                    sector=sector,
                )
                chiefs_count += 1
            except Exception as e:
                _log(f"  ! error al asegurar jefe {email}: {e}")
                db.session.rollback()
        _log(f"  = {sector_name}: {chiefs_count} jefe(s)")

    free_count = 0
    for first_name, last_name, email, dni in _SEED_FREE_JEFES:
        try:
            _ensure_jefe(
                first_name=first_name,
                last_name=last_name,
                email=email,
                dni=dni,
                role=role,
                sector=None,
            )
            free_count += 1
        except Exception as e:
            _log(f"  ! error al asegurar jefe libre {email}: {e}")
            db.session.rollback()
    _log(f"  = jefes libres (sin sector): {free_count}")


def seed_test_data(roles: dict[str, Role]) -> None:
    """Carga datos de prueba: roles operativos API, jefes por sector y personal."""
    _log("Datos de prueba...")

    # 1. Usuarios operativos API (sin sector; enunciado § usuarios)
    try:
        _ensure_test_user(
            email="alimentacion@hospital.local",
            password="password",
            first_name="Servicio",
            last_name="Alimentacion",
            dni="30000003",
            role=roles[ROLE_SERVICIO_ALIMENTACION],
            sector_id=None,
        )
        _ensure_test_user(
            email="comedor@hospital.local",
            password="password",
            first_name="Sector",
            last_name="Comedor",
            dni="30000004",
            role=roles[ROLE_SECTOR_COMEDOR],
            sector_id=None,
        )
    except Exception as e:
        _log(f"  ! aviso usuarios operativos API: {e}")

    # 2. Jefes repartidos en sectores (y algunos libres)
    try:
        seed_sector_chiefs(roles)
    except Exception as e:
        _log(f"  ! aviso jefes de sector: {e}")

    # 3. Sector base para personal / pedido de prueba
    sector = db.session.scalar(select(Sector).filter_by(name="Medicos Internos"))
    if not sector:
        sector = db.session.scalar(select(Sector).where(Sector.name.ilike("Medicos Internos")))
    if not sector:
        _log("  ! Sector Medicos Internos no encontrado para pedidos de prueba.")
        return

    jefe_email = "jefe@hospital.local"

    # 4. Obtener tipos de menú y personal
    menu_type_gen = db.session.scalar(select(MenuType).filter_by(name="General"))
    menu_type_veg = db.session.scalar(select(MenuType).filter_by(name="Vegetariano"))
    pers_type_fijo = db.session.scalar(select(PersonnelType).filter_by(name="Personal Fijo"))
    pers_type_res = db.session.scalar(select(PersonnelType).filter_by(name="Residente"))

    if not all([menu_type_gen, menu_type_veg, pers_type_fijo, pers_type_res]):
        _log("  ! Aviso: No se encontraron los tipos de menú o personal.")
        return

    # 5. Crear personal (Residentes sin sector asignado según rúbrica)
    personnel_data = [
        ("Juan", "Perez", "20000001", pers_type_fijo, menu_type_gen, sector.id),
        ("Maria", "Lopez", "20000002", pers_type_fijo, menu_type_veg, sector.id),
        ("Carlos", "Gomez", "20000003", pers_type_res, menu_type_gen, None),
        ("Ana", "Rodriguez", "20000004", pers_type_res, menu_type_veg, None),
    ]

    for first_name, last_name, dni, pers_type, menu_type, p_sector_id in personnel_data:
        try:
            existing_pers = db.session.scalar(select(Personnel).filter_by(dni=dni))
            if existing_pers is None:
                pers = Personnel(
                    first_name=first_name,
                    last_name=last_name,
                    dni=dni,
                    is_active=True,
                    sector_id=p_sector_id,
                    personnel_type_id=pers_type.id,
                    menu_type_id=menu_type.id,
                )
                db.session.add(pers)
                db.session.flush()
                _log(f"  + personal: {first_name} {last_name}")
        except Exception as e:
            _log(f"  ! aviso al sembrar personal {dni}: {e}")

    # 6. Crear un pedido de prueba pendiente para que esté disponible para autorizar
    try:
        jefe_user = db.session.scalar(select(User).filter_by(email=jefe_email))
        if jefe_user:
            today = date.today()

            existing_order = db.session.scalar(
                select(Order).filter_by(sector_id=sector.id, load_date=today)
            )
            if existing_order is None:
                sample_order = Order(
                    load_date=today,
                    service_chief_id=jefe_user.id,
                    sector_id=sector.id,
                )
                db.session.add(sample_order)
                db.session.flush()

                # Viandas de prueba
                personnel_list = list(
                    db.session.scalars(
                        select(Personnel).where(Personnel.sector_id == sector.id)
                    ).all()
                )
                meal_des = db.session.scalar(
                    select(MealType).where(MealType.type.ilike("Desayuno"))
                ) or db.session.scalar(select(MealType).filter_by(id=1))
                meal_alm = db.session.scalar(
                    select(MealType).where(MealType.type.ilike("Almuerzo"))
                ) or db.session.scalar(select(MealType).filter_by(id=2))
                all_meals = list(db.session.scalars(select(MealType)).all())
                if not meal_des and all_meals:
                    meal_des = all_meals[0]
                if not meal_alm and all_meals:
                    meal_alm = all_meals[min(1, len(all_meals) - 1)]

                for idx, p in enumerate(personnel_list[:4]):
                    m_type = meal_des if idx % 2 == 0 else meal_alm
                    if not m_type:
                        continue
                    existing_req = db.session.scalar(
                        select(RequestDetail).filter_by(
                            personnel_id=p.id,
                            meal_date=today,
                            meal_type_id=m_type.id,
                        )
                    )
                    if existing_req:
                        continue
                    cond = "Regular" if idx < 2 else "Excepcion"
                    sample_req = RequestDetail(
                        order_id=sample_order.id,
                        personnel_id=p.id,
                        meal_date=today,
                        condition=cond,
                        meal_type_id=m_type.id,
                        menu_type_id=p.menu_type_id or (menu_type_gen.id if menu_type_gen else 1),
                    )
                    db.session.add(sample_req)
                db.session.flush()
                _log(f"  + pedido de prueba creado: ID #{sample_order.id} con viandas pendientes")
    except Exception as e:
        _log(f"  ! aviso al sembrar pedido de prueba: {e}")


def run(
    admin_email: str | None = None,
    admin_password: str | None = None,
    admin_dni: str | None = None,
) -> None:
    """Punto de entrada del seed. Extender acá futuros catálogos.

    admin_email / admin_password / admin_dni: si no se pasan, seed_system_admin
    cae a ADMIN_EMAIL / ADMIN_PASSWORD / ADMIN_DNI (o defaults locales).
    """
    _log("Cargando seeds...")
    roles = seed_roles()
    user_permissions = seed_user_permissions()
    sector_permissions = seed_sector_permissions()
    personnel_permissions = seed_personnel_permissions()
    order_permissions = seed_order_permissions()
    setting_permissions = seed_setting_permissions()
    quota_permissions = seed_quota_permissions()
    authorization_permissions = seed_authorization_permissions()
    catalog_permissions = seed_catalog_permissions()
    delivery_permissions = seed_delivery_permissions()
    authorized_meal_permissions = seed_authorized_meal_permissions()
    summary_permissions = seed_summary_permissions()

    seed_admin_permissions(
        roles,
        user_permissions
        + sector_permissions
        + personnel_permissions
        + order_permissions
        + quota_permissions
        + setting_permissions
        + authorization_permissions
        + catalog_permissions
        + delivery_permissions
        + authorized_meal_permissions
        + summary_permissions,
    )

    seed_personnel_role_permissions(roles, personnel_permissions)
    seed_sector_role_permissions(roles, sector_permissions)
    seed_order_role_permissions(roles, order_permissions)
    seed_quota_role_permissions(roles, quota_permissions)
    seed_authorization_role_permissions(roles, authorization_permissions)
    seed_catalog_role_permissions(roles, catalog_permissions)
    seed_delivery_role_permissions(roles, delivery_permissions)
    seed_authorized_meal_role_permissions(roles, authorized_meal_permissions)
    seed_summary_role_permissions(roles, summary_permissions)
    seed_sectors()
    seed_personnel_types()
    seed_menu_types()
    seed_meal_types()
    seed_system_settings()
    seed_system_admin(
        roles,
        email=admin_email,
        password=admin_password,
        dni=admin_dni,
    )
    seed_test_data(roles)
    db.session.commit()
    _log("Seeds cargados exitosamente.")
