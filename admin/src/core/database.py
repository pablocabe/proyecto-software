from flask_sqlalchemy_lite import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase


db = SQLAlchemy()


def init_app(app):
    db.init_app(app)
    return db

class BaseModel(DeclarativeBase):
    """Base model for all models."""

    __abstract__ = True

def reset_db():
    #Usar solo cuando se quiere resetear la base de datos
    BaseModel.metadata.drop_all(db.engine)
    BaseModel.metadata.create_all(db.engine)


database.init_app(app)
