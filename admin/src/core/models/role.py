"""Modelo SQLAlchemy de Rol."""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import BaseModel


class Role(BaseModel):
    """Rol de usuario."""

    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    name: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True
    )

    # users es una relación de uno a muchos (list) con la tabla users
    # porque un rol puede tener muchos usuarios
    users: Mapped[list["User"]] = relationship(
        back_populates="role"
    )

    role_permissions: Mapped[list["RolePermission"]] = relationship(
        back_populates="role"
    )

    def __repr__(self) -> str:
        return f"<Role ID: {self.id}, Name: {self.name}>"