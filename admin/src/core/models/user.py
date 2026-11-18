"""Modelo SQLAlchemy de Usuario."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database import BaseModel


class User(BaseModel):
    """Usuario del sistema."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    first_name: Mapped[str] = mapped_column(String(50), nullable=False)
    last_name: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    dni: Mapped[str] = mapped_column(String(8), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    # Sube en logout de la API, al cambiar la clave, al desactivar y al cambiar
    # el rol. El JWT trae este número en el claim ver; si no coincide con el de
    # la BD, el token dejó de valer aunque no haya expirado.
    token_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_system_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    # en role_id ponemos nullable = false. Obligamos a que cada usuario tenga un rol ni bien se crea
    # el usuario
    role_id: Mapped[int] = mapped_column(Integer, ForeignKey("roles.id"), nullable=False)
    # sector_id es nullable porque un usuario tiene sector_id si es Jefe de Servicio, sino es null
    sector_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("sectors.id"), nullable=True)

    role: Mapped["Role"] = relationship(back_populates="users")
    sector: Mapped["Sector | None"] = relationship(back_populates="chiefs_of_sector")
    personnel: Mapped["Personnel | None"] = relationship(back_populates="user", uselist=False)

    # __repr__ es el método que usa Python para mostrar el objeto cuando
    # se imprime en la consola, en el shell de Flask o en un log.
    def __repr__(self) -> str:
        """Representación corta para depuración."""
        return f"<User DNI: {self.dni}, Email: {self.email}>"
