"""Acceso a BD para el catálogo de tipos de personal (PersonnelType). Sin reglas de negocio."""

from sqlalchemy import select

from core.database import db
from core.models.personnel_type import PersonnelType


class PersonnelTypeRepository:
    """Consultas sobre la tabla personnel_types."""

    @staticmethod
    def get_by_id(personnel_type_id: int) -> PersonnelType | None:
        """Obtiene un tipo de personal por id."""
        return db.session.get(PersonnelType, personnel_type_id)

    @staticmethod
    def get_by_name(name: str) -> PersonnelType | None:
        """Obtiene un tipo de personal por nombre."""
        stmt = select(PersonnelType).filter_by(name=name.strip())
        return db.session.scalar(stmt)

    @staticmethod
    def list_all() -> list[PersonnelType]:
        """Lista todos los tipos de personal ordenados por id."""
        stmt = select(PersonnelType).order_by(PersonnelType.id)
        return list(db.session.scalars(stmt).all())

