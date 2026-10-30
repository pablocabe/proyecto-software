"""Repositorio de acceso a datos de pedidos."""

from datetime import date
from sqlalchemy import select, delete
from sqlalchemy.orm import selectinload

from core.database import db
from core.models.order import Order
from core.models.request_detail import RequestDetail


from core.models.authorization import Authorization
from core.models.personnel import Personnel


class OrderRepository:
    """
    Repositorio para la entidad Order (Pedido de un Jefe de Servicio).
    Maneja exclusivamente las operaciones de base de datos con SQLAlchemy.
    """

    @staticmethod
    def save(order: Order) -> Order:
        """Guarda un pedido en la base de datos realizando commit inmediato."""
        db.session.add(order)
        db.session.commit()
        return order

    @staticmethod
    def save_with_flush(order: Order) -> Order:
        """
        Sincroniza el pedido en Postgres (flush) para generar su ID primario
        sin cerrar la transacción, permitiendo asociarle sus RequestDetails.
        """
        db.session.add(order)
        db.session.flush()
        return order

    @staticmethod
    def get_by_id(order_id: int) -> Order | None:
        """Recupera un pedido por su identificador primario."""
        return db.session.get(Order, order_id)

    @staticmethod
    def get_with_full_details(order_id: int) -> Order | None:
        """Recupera un pedido con todas sus relaciones cargadas para evitar N+1 queries."""
        stmt = (
            select(Order)
            .where(Order.id == order_id)
            .options(
                selectinload(Order.sector),
                selectinload(Order.service_chief),
                selectinload(Order.requests).selectinload(RequestDetail.personnel),
                selectinload(Order.requests).selectinload(RequestDetail.meal_type),
                selectinload(Order.requests).selectinload(RequestDetail.menu_type),
                selectinload(Order.requests).selectinload(RequestDetail.authorization).selectinload(Authorization.authorizer),
                selectinload(Order.requests).selectinload(RequestDetail.authorization).selectinload(Authorization.delivery),
            )
        )
        return db.session.scalar(stmt)

    @staticmethod
    def commit() -> None:
        """Confirma la transacción actual en la base de datos."""
        db.session.commit()

    @staticmethod
    def rollback() -> None:
        """Revierte la transacción actual en caso de error para mantener la integridad."""
        db.session.rollback()

    @staticmethod
    def find_by_sector_and_date(sector_id: int, target_date: date) -> Order | None:
        """Retorna el pedido existente para un sector y fecha (por load_date o meal_date)."""
        order = db.session.scalar(
            select(Order).filter_by(sector_id=sector_id, load_date=target_date).limit(1)
        )
        if order is not None:
            return order

        return db.session.scalar(
            select(Order)
            .join(Order.requests)
            .filter(Order.sector_id == sector_id, RequestDetail.meal_date == target_date)
            .limit(1)
        )

    @staticmethod
    def find_conflicts_for_sector_in_dates(
        sector_id: int,
        dates: list[date],
        exclude_order_id: int | None = None,
    ) -> list[dict[str, str | int]]:
        """
        Busca pedidos existentes del sector para el conjunto de fechas indicado.
        Devuelve una lista ordenada por fecha con formato [{"date": "YYYY-MM-DD", "request_id": id}].
        """
        if not dates:
            return []

        unique_dates = sorted(set(dates))
        conflicts_by_date: dict[date, int] = {}

        stmt_orders = select(Order.load_date, Order.id).where(
            Order.sector_id == sector_id,
            Order.load_date.in_(unique_dates),
        )
        if exclude_order_id is not None:
            stmt_orders = stmt_orders.where(Order.id != exclude_order_id)

        for row_date, row_id in db.session.execute(stmt_orders).all():
            conflicts_by_date.setdefault(row_date, row_id)

        stmt_requests = (
            select(RequestDetail.meal_date, RequestDetail.order_id)
            .join(RequestDetail.order)
            .where(
                Order.sector_id == sector_id,
                RequestDetail.meal_date.in_(unique_dates),
            )
        )
        if exclude_order_id is not None:
            stmt_requests = stmt_requests.where(RequestDetail.order_id != exclude_order_id)

        for row_date, row_order_id in db.session.execute(stmt_requests).all():
            conflicts_by_date.setdefault(row_date, row_order_id)

        return [
            {"date": d.isoformat(), "request_id": conflicts_by_date[d]}
            for d in sorted(conflicts_by_date)
        ]

    @staticmethod
    def exists_for_sector_and_date(sector_id: int, target_date: date) -> bool:
        """
        Verifica de forma atómica si ya existe un pedido registrado para el sector en una fecha.
        Comprueba tanto la fecha de carga (load_date) como las fechas de viandas asociadas (meal_date).
        """
        return OrderRepository.find_by_sector_and_date(sector_id, target_date) is not None

    @staticmethod
    def exists_for_sector_in_range(
        sector_id: int,
        start_date: date,
        end_date: date,
        exclude_order_id: int | None = None
    ) -> bool:
        """
        Verifica si ya existen pedidos o viandas registradas para el sector dentro de un rango de fechas.
        """
        stmt_order = select(Order.id).filter(
            Order.sector_id == sector_id,
            Order.load_date >= start_date,
            Order.load_date <= end_date
        )
        if exclude_order_id is not None:
            stmt_order = stmt_order.filter(Order.id != exclude_order_id)
        if db.session.scalar(stmt_order.limit(1)) is not None:
            return True

        stmt_req = (
            select(RequestDetail.id)
            .join(RequestDetail.order)
            .filter(
                Order.sector_id == sector_id,
                RequestDetail.meal_date >= start_date,
                RequestDetail.meal_date <= end_date
            )
        )
        if exclude_order_id is not None:
            stmt_req = stmt_req.filter(RequestDetail.order_id != exclude_order_id)
        return db.session.scalar(stmt_req.limit(1)) is not None


    @staticmethod
    def exists_for_service_chief(user_id: int) -> bool:
        """True si el usuario figura como jefe de servicio en algún pedido."""
        return db.session.scalar(
            select(Order.id).where(Order.service_chief_id == user_id).limit(1)
        ) is not None

    @staticmethod
    def exists_for_sector(sector_id: int) -> bool:
        """True si el sector tiene al menos un pedido."""
        return db.session.scalar(
            select(Order.id).where(Order.sector_id == sector_id).limit(1)
        ) is not None

    @staticmethod
    def list_orders(sector_id: int | None = None) -> list[Order]:
        """
        Obtiene la lista de pedidos, opcionalmente filtrada por sector.
        Carga las solicitudes y autorizaciones asociadas (selectinload) para evitar N+1 queries al calcular estados.
        """
        query = select(Order).options(
            selectinload(Order.sector),
            selectinload(Order.service_chief),
            selectinload(Order.requests).selectinload(RequestDetail.personnel),
            selectinload(Order.requests).selectinload(RequestDetail.meal_type),
            selectinload(Order.requests).selectinload(RequestDetail.menu_type),
            selectinload(Order.requests).selectinload(RequestDetail.authorization).selectinload(Authorization.delivery),
        ).order_by(Order.load_date.desc())
        
        if sector_id is not None:
            query = query.filter_by(sector_id=sector_id)
            
        return list(db.session.scalars(query).all())

    @staticmethod
    def delete(order: Order) -> None:
        """
        Elimina en cascada y de forma atómica un pedido y todas sus solicitudes asociadas.
        """
        # Paso 1: Eliminar primero las solicitudes hijas para respetar la foreign key
        db.session.execute(delete(RequestDetail).where(RequestDetail.order_id == order.id))
        
        # Paso 2: Eliminar el pedido padre
        db.session.delete(order)
        db.session.commit()

