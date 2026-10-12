"""Datos iniciales de la base (roles, permisos, admin, sectores, catálogos, ajustes).

Idempotente: se puede volver a ejecutar sin duplicar filas.

Credenciales del admin bootstrap (solo al crear, no al re-ejecutar):
  ADMIN_EMAIL, ADMIN_PASSWORD, ADMIN_DNI (variables de entorno).
  Si no están, se usan defaults locales de desarrollo.
"""

import os

from sqlalchemy import select

from core.constants.menu_types import MENU_TYPE_NAMES
from core.constants.personnel_types import PERSONNEL_TYPE_NAMES
from core.constants.roles import (
    ROLE_ADMINISTRADOR,
    ROLE_JEFE_DE_SERVICIO,
    ROLE_NAMES,
    ROLE_SECTOR_COMEDOR,
    ROLE_SERVICIO_ALIMENTACION,
    ROLE_SECTOR_COMEDOR,
)
from core.database import db
from core.models.menu_type import MenuType
from core.models.permission import Permission
from core.models.personnel_type import PersonnelType
from core.models.meal_type import MealType
from core.models.role import Role
from core.models.role_permission import RolePermission
from core.models.sector import Sector
from core.models.system_setting import SystemSetting
from core.models.user import User
from core.models.personnel import Personnel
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

# Defaults solo para desarrollo local. En producción: ADMIN_EMAIL / ADMIN_PASSWORD.
_DEFAULT_ADMIN_EMAIL = "admin@hospital.local"
_DEFAULT_ADMIN_PASSWORD = "adminpass"
_DEFAULT_ADMIN_DNI = "30000001"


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


def _get_or_create_personnel_type(name: str) -> PersonnelType:
    row = db.session.scalar(select(PersonnelType).filter_by(name=name))
    if row is None:
        row = PersonnelType(name=name)
        db.session.add(row)
        db.session.flush()
        print(f"  + tipo de personal: {name}")
    return row


def _get_or_create_menu_type(name: str) -> MenuType:
    row = db.session.scalar(select(MenuType).filter_by(name=name))
    if row is None:
        row = MenuType(name=name)
        db.session.add(row)
        db.session.flush()
        print(f"  + tipo de menú: {name}")
    return row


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


def seed_personnel_permissions() -> list[Permission]:
    """Carga los permisos del módulo personal (no los asigna a roles)."""
    print("Permisos de personal...")
    return [_get_or_create_permission(name) for name in PERSONNEL_PERMISSION_NAMES]


def seed_sector_permissions() -> list[Permission]:
    """Carga los permisos del módulo sectores (no los asigna a roles)."""
    print("Permisos de sectores...")
    return [_get_or_create_permission(name) for name in SECTOR_PERMISSION_NAMES]

def seed_order_permissions() -> list[Permission]:
    """Carga los permisos del módulo pedidos (no los asigna a roles)."""
    print("Permisos de pedidos...")
    return [_get_or_create_permission(name) for name in ORDER_PERMISSION_NAMES]

def seed_quota_permissions() -> list[Permission]:
    """Carga los permisos del módulo cupos."""
    print("Permisos de cupos...")
    return [
        _get_or_create_permission(name)
        for name in QUOTA_PERMISSION_NAMES
    ]

def seed_setting_permissions() -> list[Permission]:
    """Carga los permisos del módulo ajustes (no los asigna a roles)."""
    print("Permisos de ajustes...")
    return [_get_or_create_permission(name) for name in SETTING_PERMISSION_NAMES]


def seed_authorization_permissions() -> list[Permission]:
    """Carga los permisos del módulo autorizaciones."""
    print("Permisos de autorizaciones...")
    return [_get_or_create_permission(name) for name in AUTHORIZATION_PERMISSION_NAMES]


def seed_admin_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna permisos al rol Administrador (user_*, sector_*, etc.)."""
    print("Permisos del Administrador...")
    admin_role = roles[ROLE_ADMINISTRADOR]
    for permission in permissions:
        _ensure_role_permission(admin_role, permission)


def seed_personnel_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna permisos personnel_* a quien gestiona personal (enunciado §6).

    Administrador, Jefe de Servicio y Servicio de Alimentación.
    Sector Comedor no gestiona personal desde la app privada.
    """
    print("Permisos de personal por rol...")
    role_names = (
        ROLE_ADMINISTRADOR,
        ROLE_JEFE_DE_SERVICIO,
        ROLE_SERVICIO_ALIMENTACION,
    )
    for role_name in role_names:
        role = roles[role_name]
        for permission in permissions:
            _ensure_role_permission(role, permission)


def seed_sector_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna permisos de lectura de sectores al Jefe de Servicio."""
    print("Permisos de sectores por rol...")
    jefe_role = roles[ROLE_JEFE_DE_SERVICIO]
    for permission in permissions:
        if permission.name in ("sector_index", "sector_show"):
            _ensure_role_permission(jefe_role, permission)

def seed_order_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna permisos de pedidos al Jefe de Servicio y Servicio de Alimentación."""
    print("Permisos de pedidos por rol...")
    jefe_role = roles[ROLE_JEFE_DE_SERVICIO]
    alimentacion_role = roles[ROLE_SERVICIO_ALIMENTACION]
    
    for permission in permissions:
        if permission.name in ("order_index", "order_show", "order_new", "order_update", "order_destroy"):
            _ensure_role_permission(jefe_role, permission)
        if permission.name in ("order_index", "order_show", "order_update"):
            _ensure_role_permission(alimentacion_role, permission)


def seed_authorization_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna permisos de autorizaciones al Servicio de Alimentación."""
    print("Permisos de autorizaciones por rol...")
    alimentacion_role = roles[ROLE_SERVICIO_ALIMENTACION]
    for permission in permissions:
        _ensure_role_permission(alimentacion_role, permission)

def seed_quota_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna los permisos del módulo cupos según el rol."""
    print("Permisos de cupos por rol...")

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

def seed_authorization_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna permisos de autorizaciones al Servicio de Alimentación."""
    print("Permisos de autorizaciones por rol...")
    alimentacion_role = roles[ROLE_SERVICIO_ALIMENTACION]
    for permission in permissions:
        _ensure_role_permission(alimentacion_role, permission)

def seed_quota_role_permissions(
    roles: dict[str, Role],
    permissions: list[Permission],
) -> None:
    """Asigna los permisos del módulo cupos según el rol."""
    print("Permisos de cupos por rol...")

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

def seed_sectors() -> list[Sector]:
    """Instancia todos los sectores/servicios del listado [*2] del enunciado."""
    print("Sectores...")
    return [
        _get_or_create_sector(name, f"Sector/servicio: {name}")
        for name in _SEED_SECTOR_NAMES
    ]


def seed_personnel_types() -> list[PersonnelType]:
    """Catálogo de tipos de personal (enunciado [*1])."""
    print("Tipos de personal...")
    return [_get_or_create_personnel_type(name) for name in PERSONNEL_TYPE_NAMES]


def seed_menu_types() -> list[MenuType]:
    """Catálogo de tipos de menú (enunciado [*3])."""
    print("Tipos de menú...")
    return [_get_or_create_menu_type(name) for name in MENU_TYPE_NAMES]


def seed_meal_types() -> list[MealType]:
    """Catálogo de tipos de comida."""
    print("Tipos de comida...")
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
            print(f"  + comida: {name}")
        results.append(row)
    return results


def seed_system_settings() -> SystemSetting:
    """Fila única de ajustes del sistema (enunciado §8).

    id=1 fijo (CheckConstraint singleton). Si ya existe, no la modifica.
    """
    print("Ajustes del sistema...")
    existing = db.session.get(SystemSetting, 1)
    if existing is not None:
        print("  = ya existe: system_settings id=1")
        return existing

    settings = SystemSetting(
        id=1,
        items_per_page=_DEFAULT_ITEMS_PER_PAGE,
        is_maintenance=False,
        maintenance_message=_DEFAULT_MAINTENANCE_MESSAGE,
    )
    db.session.add(settings)
    db.session.flush()
    print(
        f"  + items_per_page={_DEFAULT_ITEMS_PER_PAGE}, "
        "is_maintenance=False"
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
    email = email or os.environ.get("ADMIN_EMAIL", _DEFAULT_ADMIN_EMAIL)
    password = password or os.environ.get(
        "ADMIN_PASSWORD", _DEFAULT_ADMIN_PASSWORD
    )
    dni = dni or os.environ.get("ADMIN_DNI", _DEFAULT_ADMIN_DNI)

    print("Usuario administrador de sistema...")
    existing = db.session.scalar(select(User).filter_by(email=email))
    if existing is not None:
        print(f"  = ya existe: {email}")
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
    print(f"  + {email}")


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
    existing = db.session.scalar(select(User).filter_by(email=email))
    if existing is not None:
        print(f"  = ya existe: {email}")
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
    print(f"  + {email}")
    return user


def seed_test_data(roles: dict[str, Role]) -> None:
    """Carga datos de prueba: roles operativos API, Jefe y personal (solo desarrollo)."""
    print("Datos de prueba...")

    # 1. Usuarios operativos API (sin sector; enunciado § usuarios)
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

    # 2. Obtener sector para Jefe / personal de prueba
    sector = db.session.scalar(select(Sector).filter_by(name="Medicos Internos"))
    if not sector:
        return

    # 3. Crear Jefe de Servicio
    jefe_email = "jefe@hospital.local"
    existing_jefe = db.session.scalar(select(User).filter_by(email=jefe_email))
    if existing_jefe is None:
        jefe = User(
            first_name="Jefe",
            last_name="Prueba",
            email=jefe_email,
            dni="30000002",
            password_hash=hash_password("password"),
            is_active=True,
            is_system_admin=False,
            role_id=roles[ROLE_JEFE_DE_SERVICIO].id,
            sector_id=sector.id,
        )
        db.session.add(jefe)
        db.session.flush()

        # Crear la entidad Personnel para que pueda pedir comida para sí mismo
        from core.services.personnel_service import PersonnelService
        PersonnelService.sync_user_as_personnel(jefe)

        print(f"  + jefe: {jefe_email}")
    else:
        # Asegurarnos de que tenga su entidad Personnel vinculada incluso si ya existía
        from core.services.personnel_service import PersonnelService
        PersonnelService.sync_user_as_personnel(existing_jefe)

    # 4. Obtener tipos de menú y personal
    menu_type_gen = db.session.scalar(select(MenuType).filter_by(name="General"))
    menu_type_veg = db.session.scalar(select(MenuType).filter_by(name="Vegetariano"))
    pers_type_fijo = db.session.scalar(select(PersonnelType).filter_by(name="Personal Fijo"))
    pers_type_res = db.session.scalar(select(PersonnelType).filter_by(name="Residente"))

    if not all([menu_type_gen, menu_type_veg, pers_type_fijo, pers_type_res]):
        print("  ! Error: No se encontraron los tipos de menú o personal.")
        return

    # 5. Crear personal
    personnel_data = [
        ("Juan", "Perez", "20000001", pers_type_fijo, menu_type_gen),
        ("Maria", "Lopez", "20000002", pers_type_fijo, menu_type_veg),
        ("Carlos", "Gomez", "20000003", pers_type_res, menu_type_gen),
        ("Ana", "Rodriguez", "20000004", pers_type_res, menu_type_veg),
    ]

    for first_name, last_name, dni, pers_type, menu_type in personnel_data:
        existing_pers = db.session.scalar(select(Personnel).filter_by(dni=dni))
        if existing_pers is None:
            pers = Personnel(
                first_name=first_name,
                last_name=last_name,
                dni=dni,
                is_active=True,
                sector_id=sector.id,
                personnel_type_id=pers_type.id,
                menu_type_id=menu_type.id,
            )
            db.session.add(pers)
            db.session.flush()
            print(f"  + personal: {first_name} {last_name}")

    # 5. Crear usuario de Servicio de Alimentación (para operar autorizaciones y cupos)
    alim_email = "alimentacion@hospital.local"
    existing_alim = db.session.scalar(select(User).filter_by(email=alim_email))
    if existing_alim is None:
        alim_user = User(
            first_name="Responsable",
            last_name="Alimentación",
            email=alim_email,
            dni="30000003",
            password_hash=hash_password("password"),
            is_active=True,
            is_system_admin=False,
            role_id=roles[ROLE_SERVICIO_ALIMENTACION].id,
            sector_id=None,
        )
        db.session.add(alim_user)
        db.session.flush()
        print(f"  + alimentación: {alim_email}")

    # 6. Crear un pedido de prueba pendiente para que esté disponible para autorizar
    jefe_user = db.session.scalar(select(User).filter_by(email=jefe_email))
    if jefe_user:
        from datetime import date
        today = date.today()
        from core.models.order import Order
        from core.models.request_detail import RequestDetail

        existing_order = db.session.scalar(select(Order).filter_by(sector_id=sector.id, load_date=today))
        if existing_order is None:
            sample_order = Order(
                load_date=today,
                service_chief_id=jefe_user.id,
                sector_id=sector.id,
            )
            db.session.add(sample_order)
            db.session.flush()

            # Viandas de prueba
            personnel_list = list(db.session.scalars(select(Personnel).where(Personnel.sector_id == sector.id)).all())
            meal_des = db.session.scalar(select(MealType).filter_by(id=1))
            meal_alm = db.session.scalar(select(MealType).filter_by(id=2))

            for idx, p in enumerate(personnel_list[:4]):
                m_type = meal_des if idx % 2 == 0 else meal_alm
                cond = "Regular" if idx < 2 else "Excepcion"
                sample_req = RequestDetail(
                    order_id=sample_order.id,
                    personnel_id=p.id,
                    meal_date=today,
                    condition=cond,
                    meal_type_id=m_type.id if m_type else 1,
                    menu_type_id=p.menu_type_id,
                )
                db.session.add(sample_req)
            print(f"  + pedido de prueba creado: ID #{sample_order.id} con viandas pendientes")


def run(
    admin_email: str | None = None,
    admin_password: str | None = None,
) -> None:
    """Punto de entrada del seed. Extender acá futuros catálogos."""
    print("Cargando seeds...")
    roles = seed_roles()
    user_permissions = seed_user_permissions()
    sector_permissions = seed_sector_permissions()
    personnel_permissions = seed_personnel_permissions()
    order_permissions = seed_order_permissions()
    setting_permissions = seed_setting_permissions()
    quota_permissions = seed_quota_permissions()

    seed_admin_permissions(roles, user_permissions + sector_permissions + personnel_permissions + order_permissions + quota_permissions + setting_permissions,)

    seed_personnel_role_permissions(roles, personnel_permissions)
    seed_sector_role_permissions(roles, sector_permissions)
    seed_order_role_permissions(roles, order_permissions)
    seed_quota_role_permissions(roles, quota_permissions)
    seed_authorization_role_permissions(roles, authorization_permissions)
    seed_sectors()
    seed_personnel_types()
    seed_menu_types()
    seed_meal_types()
    seed_system_settings()
    seed_system_admin(
        roles,
        email=admin_email,
        password=admin_password,
    )
    seed_test_data(roles)
    db.session.commit()
    print("Seeds cargados.")
