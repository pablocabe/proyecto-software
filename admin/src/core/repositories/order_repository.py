"""Repositorio de acceso a datos de pedidos."""

from datetime import date

from sqlalchemy import and_, delete, exists, func, select
from sqlalchemy.orm import selectinload

from core.database import db
from core.models.authorization import Authorization
from core.models.order import Order
from core.models.request_detail import RequestDetail


class OrderRepository:
    """
    Repositorio para la entidad Order (Pedido de un Jefe de Servicio).
    Maneja exclusivamente las operaciones de base de datos con SQLAlchemy.
    """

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
    def find_by_sector_and_date(sector_id: int, target_date: date) -> Order | None:
        """Busca un pedido del sector para una fecha determinada."""
        stmt = (
            select(Order)
            .where(
                Order.sector_id == sector_id,
                Order.load_date == target_date,
            )
            .order_by(Order.id.asc())
            .limit(1)
        )
        return db.session.scalar(stmt)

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
                selectinload(Order.requests)
                .selectinload(RequestDetail.authorization)
                .selectinload(Authorization.authorizer),
                selectinload(Order.requests)
                .selectinload(RequestDetail.authorization)
                .selectinload(Authorization.delivery),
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
    def refresh(order: Order) -> None:
        """Actualiza la instancia de Order con los datos actuales de la base de datos."""
        db.session.refresh(order)

    @staticmethod
    def find_conflicts_for_sector_in_dates(
        sector_id: int,
        dates: list[date],
        exclude_order_id: int | None = None,
    ) -> list[dict[str, str | int]]:
        """
        Busca pedidos existentes del sector para el conjunto de fechas indicado.
        Devuelve una lista ordenada por fecha con formato [{"date": "YYYY-MM-DD", "request_id":
        id}].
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
    def exists_for_service_chief(user_id: int) -> bool:
        """True si el usuario figura como jefe de servicio en algún pedido."""
        return (
            db.session.scalar(select(Order.id).where(Order.service_chief_id == user_id).limit(1))
            is not None
        )

    @staticmethod
    def exists_for_sector(sector_id: int) -> bool:
        """True si el sector tiene al menos un pedido."""
        return (
            db.session.scalar(select(Order.id).where(Order.sector_id == sector_id).limit(1))
            is not None
        )

    @staticmethod
    def list_orders(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
        condition: str | None = None,
        page: int | None = None,
        per_page: int | None = None,
    ) -> tuple[list[Order], int]:
        """Lista pedidos con filtros y paginación en SQL.

        Fecha/comida/menú/condición se aplican con EXISTS sobre viandas.
        El estado consolidado no se filtra acá (se calcula en el servicio).
        """
        id_stmt = select(Order.id)

        if sector_id is not None:
            id_stmt = id_stmt.where(Order.sector_id == sector_id)

        detail_clauses = [RequestDetail.order_id == Order.id]
        if start_date is not None:
            detail_clauses.append(RequestDetail.meal_date >= start_date)
        if end_date is not None:
            detail_clauses.append(RequestDetail.meal_date <= end_date)
        if meal_type_id is not None:
            detail_clauses.append(RequestDetail.meal_type_id == meal_type_id)
        if menu_type_id is not None:
            detail_clauses.append(RequestDetail.menu_type_id == menu_type_id)
        if condition is not None:
            detail_clauses.append(RequestDetail.condition == condition)
        if len(detail_clauses) > 1:
            id_stmt = id_stmt.where(exists(select(1).where(and_(*detail_clauses))))

        count_stmt = select(func.count()).select_from(id_stmt.subquery())
        total = db.session.scalar(count_stmt) or 0
        if total == 0:
            return [], 0

        id_stmt = id_stmt.order_by(Order.load_date.desc(), Order.id.desc())
        if page is not None and per_page is not None:
            page = max(1, page)
            per_page = max(1, per_page)
            id_stmt = id_stmt.offset((page - 1) * per_page).limit(per_page)

        order_ids = list(db.session.scalars(id_stmt).all())
        if not order_ids:
            return [], total

        orders_stmt = (
            select(Order)
            .where(Order.id.in_(order_ids))
            .options(
                selectinload(Order.sector),
                selectinload(Order.requests).selectinload(RequestDetail.meal_type),
                selectinload(Order.requests).selectinload(RequestDetail.menu_type),
                selectinload(Order.requests).selectinload(RequestDetail.authorization),
            )
        )
        by_id = {order.id: order for order in db.session.scalars(orders_stmt).all()}
        return [by_id[oid] for oid in order_ids if oid in by_id], total

    @staticmethod
    def delete(order: Order) -> None:
        """
        Elimina en cascada y de forma atómica un pedido y todas sus solicitudes asociadas.
        """
        # Paso 1: Eliminar primero las autorizaciones hijas de las solicitudes del pedido
        req_ids = select(RequestDetail.id).where(RequestDetail.order_id == order.id)
        db.session.execute(
            delete(Authorization).where(Authorization.request_detail_id.in_(req_ids))
        )

        # Paso 2: Eliminar solicitudes hijas para respetar la foreign key
        db.session.execute(delete(RequestDetail).where(RequestDetail.order_id == order.id))

        # Paso 3: Eliminar el pedido padre
        db.session.delete(order)
        db.session.commit()
