from core.database import db
from core.models.request_detail import RequestDetail

class RequestDetailRepository:
    """
    Repositorio para la entidad RequestDetail (Solicitud).
    Maneja las operaciones de base de datos con SQLAlchemy.
    """
    
    @staticmethod
    def save(request_detail: RequestDetail) -> RequestDetail:
        """Guarda una solicitud individual en la base de datos."""
        db.session.add(request_detail)
        db.session.commit()
        return request_detail

    @staticmethod
    def save_all(request_details: list[RequestDetail]) -> list[RequestDetail]:
        """Guarda una lista de solicitudes en bloque."""
        db.session.add_all(request_details)
        db.session.commit()
        return request_details

    @staticmethod
    def save_all_with_flush(request_details: list[RequestDetail]) -> list[RequestDetail]:
        """
        Guarda en bloque enviando los datos a Postgres (flush)
        sin cerrar la transacción final, útil para validar constraints.
        """
        db.session.add_all(request_details)
        db.session.flush()
        return request_details

    @staticmethod
    def rollback():
        """Deshace los cambios no guardados en la transacción actual."""
        db.session.rollback()

    @staticmethod
    def exists(personnel_id: int, meal_date, meal_type_id: int) -> bool:
        """
        Verifica si ya existe una solicitud para una persona, 
        en una fecha específica, para un tipo de comida específico.
        """
        from sqlalchemy import select
        query = select(RequestDetail).filter_by(
            personnel_id=personnel_id,
            meal_date=meal_date,
            meal_type_id=meal_type_id
        )
        return db.session.scalar(query) is not None
