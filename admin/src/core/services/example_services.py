# src/core/services/example_services.py
from core.repositories.example_repository import UserRepository
from core.models.user import User

class ExampleService:
    """Maneja la lógica de negocio"""

    @staticmethod
    def find_user_by_id(user_id: int) -> User | None:
        return UserRepository.get_by_id(user_id)

    @staticmethod
    def register_user(user_data: dict) -> User:
        # Reglas de negocio (verificar que el email no esté duplicado)
        existing = UserRepository.get_by_email(user_data.get("email", ""))
        if existing:
            raise ValueError("El email ya se encuentra registrado.") 
        # Aca van los validadores de datos y otras reglas de negocio necesarias antes de crear el usuario
        
        new_user = User(**user_data)

        return UserRepository.save(new_user)