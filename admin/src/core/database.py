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
