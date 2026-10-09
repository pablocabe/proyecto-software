"""Lógica de negocio del catálogo de tipos de personal. Sin Flask."""

from core.models.personnel_type import PersonnelType
from core.repositories.personnel_type_repository import PersonnelTypeRepository


class PersonnelTypeService:
    """Servicio para consultas y reglas de tipos de personal."""

    @staticmethod
    def get(personnel_type_id: int) -> PersonnelType | None:
        return PersonnelTypeRepository.get_by_id(personnel_type_id)

    @staticmethod
    def get_by_name(name: str) -> PersonnelType | None:
        return PersonnelTypeRepository.get_by_name(name)

    @staticmethod
    def list_all() -> list[PersonnelType]:
        return PersonnelTypeRepository.list_all()
