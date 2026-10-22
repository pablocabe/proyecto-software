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
