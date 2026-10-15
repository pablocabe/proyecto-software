"""Repositorio para la entidad Delivery.

Maneja exclusivamente consultas y persistencia con SQLAlchemy.
"""

from datetime import date, datetime
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload

from core.database import db
from core.models.delivery import Delivery
from core.models.authorization import Authorization
from core.models.request_detail import RequestDetail
from core.models.order import Order
from core.constants.authorizations import AUTHORIZATION_STATUS_AUTORIZADA


class DeliveryRepository:
    """Acceso a datos de entregas físicas de viandas (Sector Comedor)."""

    @staticmethod
    def save_with_flush(delivery: Delivery) -> Delivery:
        """Agrega la entrega y realiza flush en la transacción actual."""
        db.session.add(delivery)
        db.session.flush()
        return delivery

    @staticmethod
    def save_all_with_flush(deliveries: list[Delivery]) -> list[Delivery]:
        """Agrega un lote de entregas y realiza flush en la transacción actual."""
        db.session.add_all(deliveries)
        db.session.flush()
        return deliveries

    @staticmethod
    def commit() -> None:
        """Confirma la transacción actual en la base de datos."""
        db.session.commit()

    @staticmethod
    def rollback() -> None:
        """Revierte la transacción actual en la base de datos."""
        db.session.rollback()

    @staticmethod
    def get_by_id(delivery_id: int) -> Delivery | None:
        """Obtiene una entrega por ID cargando todas las relaciones necesarias."""
        stmt = (
            select(Delivery)
            .where(Delivery.id == delivery_id)
            .options(
                selectinload(Delivery.user),
                selectinload(Delivery.authorization)
                .selectinload(Authorization.request_detail)
                .selectinload(RequestDetail.personnel),
                selectinload(Delivery.authorization)
                .selectinload(Authorization.request_detail)
                .selectinload(RequestDetail.meal_type),
                selectinload(Delivery.authorization)
                .selectinload(Authorization.request_detail)
                .selectinload(RequestDetail.menu_type),
                selectinload(Delivery.authorization)
                .selectinload(Authorization.request_detail)
                .selectinload(RequestDetail.order)
                .selectinload(Order.sector),
            )
        )
        return db.session.scalar(stmt)

    @staticmethod
    def get_by_authorization_id(authorization_id: int) -> Delivery | None:
        """Obtiene la entrega de una autorización si ya fue realizada."""
        stmt = select(Delivery).where(Delivery.authorization_id == authorization_id)
        return db.session.scalar(stmt)

    @staticmethod
    def exists_for_user(user_id: int) -> bool:
        """True si el usuario registró al menos una entrega."""
        return db.session.scalar(
            select(Delivery.id).where(Delivery.user_id == user_id).limit(1)
        ) is not None

    @staticmethod
    def count_for_sector_and_meal(
        sector_id: int,
        meal_type_id: int,
        *,
        meal_date: date,
    ) -> int:
        """Cantidad de entregas de un sector y tipo de comida en una fecha."""
        stmt = (
            select(func.count(Delivery.id))
            .join(Delivery.authorization)
            .join(Authorization.request_detail)
            .join(RequestDetail.order)
            .where(
                Order.sector_id == sector_id,
                RequestDetail.meal_type_id == meal_type_id,
                RequestDetail.meal_date == meal_date,
            )
        )
        return db.session.scalar(stmt) or 0

    @staticmethod
    def list_deliveries(
        *,
        delivery_date: date | None = None,
        sector_id: int | None = None,
        meal_type_id: int | None = None,
        page: int = 1,
        per_page: int = 25,
    ) -> tuple[list[Delivery], int]:
        """Lista entregas paginadas con filtros de fecha, sector y tipo de comida."""
        stmt = (
            select(Delivery)
            .join(Delivery.authorization)
            .join(Authorization.request_detail)
            .options(
                selectinload(Delivery.user),
                selectinload(Delivery.authorization)
                .selectinload(Authorization.request_detail)
                .selectinload(RequestDetail.personnel),
                selectinload(Delivery.authorization)
                .selectinload(Authorization.request_detail)
                .selectinload(RequestDetail.meal_type),
                selectinload(Delivery.authorization)
                .selectinload(Authorization.request_detail)
                .selectinload(RequestDetail.menu_type),
                selectinload(Delivery.authorization)
                .selectinload(Authorization.request_detail)
                .selectinload(RequestDetail.order)
                .selectinload(Order.sector),
            )
        )

        count_stmt = (
            select(func.count(Delivery.id))
            .join(Delivery.authorization)
            .join(Authorization.request_detail)
        )

        if delivery_date is not None:
            stmt = stmt.where(RequestDetail.meal_date == delivery_date)
            count_stmt = count_stmt.where(RequestDetail.meal_date == delivery_date)

        if sector_id is not None:
            stmt = stmt.join(RequestDetail.order).where(Order.sector_id == sector_id)
            count_stmt = count_stmt.join(RequestDetail.order).where(Order.sector_id == sector_id)

        if meal_type_id is not None:
            stmt = stmt.where(RequestDetail.meal_type_id == meal_type_id)
            count_stmt = count_stmt.where(RequestDetail.meal_type_id == meal_type_id)

        total = db.session.scalar(count_stmt) or 0

        stmt = stmt.order_by(Delivery.delivered_at.desc())
        stmt = stmt.offset((page - 1) * per_page).limit(per_page)

        items = list(db.session.scalars(stmt).all())
        return items, total

    @staticmethod
    def get_authorized_meals_for_summary(
        *,
        target_date: date,
        meal_type_id: int | None = None,
        sector_id: int | None = None,
    ) -> list[RequestDetail]:
        """Recupera solicitudes autorizadas para cálculo de resúmenes de entregas."""
        stmt = (
            select(RequestDetail)
            .join(RequestDetail.authorization)
            .options(
                selectinload(RequestDetail.meal_type),
                selectinload(RequestDetail.menu_type),
                selectinload(RequestDetail.order),
                selectinload(RequestDetail.authorization).selectinload(Authorization.delivery),
            )
            .where(
                RequestDetail.meal_date == target_date,
                Authorization.status == AUTHORIZATION_STATUS_AUTORIZADA,
            )
        )

        if meal_type_id is not None:
            stmt = stmt.where(RequestDetail.meal_type_id == meal_type_id)

        if sector_id is not None:
            stmt = stmt.join(RequestDetail.order).where(Order.sector_id == sector_id)

        return list(db.session.scalars(stmt).all())

