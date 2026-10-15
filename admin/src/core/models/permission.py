"""Modelo SQLAlchemy de Permiso."""

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import BaseModel


class Permission(BaseModel):
    """Permiso del sistema."""
    __tablename__ = "permissions"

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

    role_permissions: Mapped[list["RolePermission"]] = relationship(
        back_populates="permission"
    )

    def __repr__(self) -> str:
        return f"<Permission ID: {self.id}, Name: {self.name}>"