"""Modelo SQLAlchemy de Rol-Permiso."""

from sqlalchemy import ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import BaseModel


class RolePermission(BaseModel):
    """Asociación entre un rol y un permiso."""
    __tablename__ = "role_permissions"

    role_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("roles.id"),
        primary_key=True
    )

    permission_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("permissions.id"),
        primary_key=True
    )

    role: Mapped["Role"] = relationship(
        back_populates="role_permissions"
    )

    permission: Mapped["Permission"] = relationship(
        back_populates="role_permissions"
    )