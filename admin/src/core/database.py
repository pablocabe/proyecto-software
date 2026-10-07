from flask_sqlalchemy_lite import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

db = SQLAlchemy()


def init_app(app):
    db.init_app(app)
    return db

class BaseModel(DeclarativeBase):
    """Base model class for all models."""

    __abstract__ = True
def create_tables():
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
