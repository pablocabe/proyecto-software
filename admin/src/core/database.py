"""Configuración de la base de datos y modelo base SQLAlchemy."""

from flask_sqlalchemy_lite import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

db = SQLAlchemy()


def init_app(app):
    """Registra la extensión de base de datos en la app Flask."""
    db.init_app(app)
    return db

class BaseModel(DeclarativeBase):
    """Clase base de todos los modelos SQLAlchemy."""

    __abstract__ = True
def create_tables():
    """Crea las tablas que falten en la base de datos."""
    print("Creating database tables...")
    # importamos todos los modelos de la carpeta models
    # consultarle al profe si es una mala práctica importar los modelos acá
    from core.models import MenuType  # pyright: ignore[reportUnusedImport]
    from core.models import Personnel  # pyright: ignore[reportUnusedImport]
    from core.models import PersonnelType  # pyright: ignore[reportUnusedImport]
    from core.models import Role  # pyright: ignore[reportUnusedImport]
    from core.models import Sector  # pyright: ignore[reportUnusedImport]
    from core.models import SystemSetting  # pyright: ignore[reportUnusedImport]
    from core.models import User  # pyright: ignore[reportUnusedImport]
    from core.models import MealType  # pyright: ignore[reportUnusedImport]
    from core.models import Quota  # pyright: ignore[reportUnusedImport]
    from core.models import Permission  # pyright: ignore[reportUnusedImport]
    from core.models import RolePermission  # pyright: ignore[reportUnusedImport]
    from core.models import Order  # pyright: ignore[reportUnusedImport]
    from core.models import RequestDetail  # pyright: ignore[reportUnusedImport]
    from core.models import Authorization  # pyright: ignore[reportUnusedImport]
    from core.models import Delivery       # pyright: ignore[reportUnusedImport]
    BaseModel.metadata.create_all(db.engine)
    _ensure_user_token_version()
    _ensure_system_setting_hours()
    _ensure_order_columns()
    _ensure_authorization_columns()

# Más adelante lo borramos cuando todos corramos la app
def _ensure_user_token_version() -> None:
    """Agrega users.token_version si la tabla ya existía sin esa columna.

    create_all no altera tablas viejas. Sin esta columna el JWT no puede
    revocarse en una base que ya estaba creada.
    """
    from sqlalchemy import inspect, text

    inspector = inspect(db.engine)
    if "users" not in inspector.get_table_names():
        return
    column_names = {column["name"] for column in inspector.get_columns("users")}
    if "token_version" in column_names:
        return
    with db.engine.begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE users "
                "ADD COLUMN token_version INTEGER NOT NULL DEFAULT 0"
            )
        )

# Este también más adelante lo borramos
def _ensure_system_setting_hours() -> None:
    """Agrega horarios de comida y corte si la tabla ya existía sin esas columnas.

    create_all no altera tablas viejas. Sin estas columnas Ajustes no puede
    guardar el inicio y el fin de cada comida ni la hora límite del día anterior.
    """
    from sqlalchemy import inspect, text

    from core.constants.meal_hours import DEFAULT_ORDER_CUTOFF, MEAL_WINDOW_DEFAULTS

    inspector = inspect(db.engine)
    if "system_settings" not in inspector.get_table_names():
        return
    existing = {column["name"] for column in inspector.get_columns("system_settings")}
    pending: list[tuple[str, str]] = []
    for window in MEAL_WINDOW_DEFAULTS:
        pending.append((f"{window.key}_start", window.start.strftime("%H:%M:%S")))
        pending.append((f"{window.key}_end", window.end.strftime("%H:%M:%S")))
    pending.append(("order_cutoff", DEFAULT_ORDER_CUTOFF.strftime("%H:%M:%S")))
    missing = [(name, clock) for name, clock in pending if name not in existing]
    if not missing:
        return
    with db.engine.begin() as connection:
        for name, clock in missing:
            connection.execute(
                text(
                    f"ALTER TABLE system_settings "
                    f"ADD COLUMN {name} TIME NOT NULL DEFAULT '{clock}'"
                )
            )

def _ensure_order_columns() -> None:
    """Agrega updated_at y rejection_reason si la tabla ya existía sin esas columnas.

    create_all no altera tablas viejas. Sin estas columnas la API no puede
    hacer control de concurrencia optimista ni almacenar el motivo de rechazo.
    """
    from sqlalchemy import inspect, text

    inspector = inspect(db.engine)
    if "orders" not in inspector.get_table_names():
        return
    existing = {column["name"] for column in inspector.get_columns("orders")}
    with db.engine.begin() as connection:
        if "updated_at" not in existing:
            connection.execute(
                text(
                    "ALTER TABLE orders "
                    "ADD COLUMN updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"
                )
            )
        if "rejection_reason" not in existing:
            connection.execute(
                text(
                    "ALTER TABLE orders "
                    "ADD COLUMN rejection_reason VARCHAR(500) NULL"
                )
            )


def _ensure_authorization_columns() -> None:
    """Agrega previous_status si la tabla authorizations ya existía sin esa columna."""
    from sqlalchemy import inspect, text

    inspector = inspect(db.engine)
    if "authorizations" not in inspector.get_table_names():
        return
    existing = {column["name"] for column in inspector.get_columns("authorizations")}
    if "previous_status" in existing:
        return
    with db.engine.begin() as connection:
        connection.execute(
            text(
                "ALTER TABLE authorizations "
                "ADD COLUMN previous_status VARCHAR(50) NULL"
            )
        )

# Utilizar solo cuando se quiere resetear la base de datos
def reset_db():
    """Elimina y recrea todas las tablas."""
    print("Resetting database...")
    from core.models import MenuType  # pyright: ignore[reportUnusedImport]
    from core.models import Personnel  # pyright: ignore[reportUnusedImport]
    from core.models import PersonnelType  # pyright: ignore[reportUnusedImport]
    from core.models import Role  # pyright: ignore[reportUnusedImport]
    from core.models import Sector  # pyright: ignore[reportUnusedImport]
    from core.models import SystemSetting  # pyright: ignore[reportUnusedImport]
    from core.models import User  # pyright: ignore[reportUnusedImport]
    from core.models import MealType  # pyright: ignore[reportUnusedImport]
    from core.models import Quota  # pyright: ignore[reportUnusedImport]
    from core.models import Permission  # pyright: ignore[reportUnusedImport]
    from core.models import RolePermission  # pyright: ignore[reportUnusedImport]
    from core.models import Order  # pyright: ignore[reportUnusedImport]
    from core.models import RequestDetail  # pyright: ignore[reportUnusedImport]
    from core.models import Authorization  # pyright: ignore[reportUnusedImport]
    from core.models import Delivery       # pyright: ignore[reportUnusedImport]
    BaseModel.metadata.drop_all(db.engine)
    BaseModel.metadata.create_all(db.engine)
