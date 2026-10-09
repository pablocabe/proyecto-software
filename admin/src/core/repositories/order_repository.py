from core.database import db
from core.models.order import Order

class OrderRepository:
    """
    Repositorio para la entidad Order (Pedido de un Jefe de Servicio).
    Maneja exclusivamente las operaciones de base de datos con SQLAlchemy.
    """

    @staticmethod
    def save(order: Order) -> Order:
        """Guarda un pedido en la base de datos."""
        db.session.add(order)
        db.session.commit()
        return order

    @staticmethod
    def save_with_flush(order: Order) -> Order:
        """
        Guarda el pedido y hace un flush para obtener el ID generado
        sin cerrar la transacción todavía (útil para guardar el Order
        antes de sus RequestDetails en la misma transacción).
        """
        db.session.add(order)
        db.session.flush()
        return order

    @staticmethod
    def get_by_id(order_id: int) -> Order | None:
        """Obtiene un pedido por su ID."""
        return db.session.get(Order, order_id)

    @staticmethod
    def commit():
        """Confirma la transacción final en la base de datos."""
        db.session.commit()

    @staticmethod
    def rollback():
        """Revierte la transacción actual en caso de error."""
        db.session.rollback()

