# src/core/repositories/user_repository.py
from core.database import db
from core.models.user import User

class UserRepository:
    """Maneja todas las operaciones de base de datos para la entidad User"""
    
    @staticmethod
    def get_by_id(user_id: int) -> User | None:
        return db.session.get(User, user_id)

    @staticmethod
    def get_by_email(email: str) -> User | None:
        return db.session.scalar(db.select(User).filter_by(email=email))

    @staticmethod
    def list_all() -> list[User]:
        return db.session.scalars(db.select(User)).all()

    @staticmethod
    def save(user: User) -> User:
        db.session.add(user)
        db.session.commit()
        return user