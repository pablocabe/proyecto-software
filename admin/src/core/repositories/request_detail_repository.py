"""Repositorio de acceso a datos de solicitudes (viandas individuales)."""

from datetime import date
from sqlalchemy import func, select, or_, delete
from sqlalchemy.orm import selectinload

from core.database import db
from core.models.request_detail import RequestDetail
from core.models.order import Order
from core.models.personnel import Personnel
from core.models.authorization import Authorization
from core.models.sector import Sector
from core.models.meal_type import MealType


class RequestDetailRepository:
    """
    Repositorio para la entidad RequestDetail (Solicitud / Vianda individual).
    Encargado exclusivamente de las operaciones de persistencia y consultas en base de datos.
    """
    
    @staticmethod
    def save(request_detail: RequestDetail) -> RequestDetail:
        """Persiste una solicitud individual en la base de datos realizando commit."""
        db.session.add(request_detail)
        db.session.commit()
        return request_detail

    @staticmethod
    def save_all(request_details: list[RequestDetail]) -> list[RequestDetail]:
        """Persiste un lote de solicitudes en la base de datos realizando commit."""
        db.session.add_all(request_details)
        db.session.commit()
        return request_details

    @staticmethod
    def save_all_with_flush(request_details: list[RequestDetail]) -> list[RequestDetail]:
        """
        Envía un lote de solicitudes a la base de datos (flush) dentro de la transacción actual
        sin realizar commit, permitiendo validar restricciones y relaciones antes del guardado final.
        """
        db.session.add_all(request_details)
        db.session.flush()
        return request_details

    @staticmethod
    def delete_by_order_id(order_id: int) -> None:
        """Elimina de la base de datos todas las solicitudes de un pedido realizando flush."""
        db.session.execute(delete(RequestDetail).where(RequestDetail.order_id == order_id))
        db.session.flush()

    @staticmethod
    def rollback() -> None:
        """Revierte cualquier cambio pendiente no confirmado en la sesión actual de la base de datos."""
        db.session.rollback()

    @staticmethod
    def exists(personnel_id: int, meal_date: date, meal_type_id: int) -> bool:
        """
        Verifica de forma atómica si una persona ya tiene asignada una comida específica
        en una fecha determinada para evitar pedidos duplicados.
        """
        query = select(RequestDetail).filter_by(
            personnel_id=personnel_id,
            meal_date=meal_date,
            meal_type_id=meal_type_id
        )
        return db.session.scalar(query) is not None

    @staticmethod
    def get_by_id(request_id: int) -> RequestDetail | None:
        """Obtiene una vianda individual por su ID primario."""
        return db.session.get(RequestDetail, request_id)

    @staticmethod
    def get_by_order_id(order_id: int) -> list[RequestDetail]:
        """Obtiene todas las viandas de un pedido en su orden original de incorporación (ID ascendente)."""
        stmt = (
            select(RequestDetail)
            .where(RequestDetail.order_id == order_id)
            .order_by(RequestDetail.id.asc())
        )
        return list(db.session.scalars(stmt).all())

    @staticmethod
    def count_regular_excluding_order(
        sector_id: int,
        meal_date: date,
        meal_type_id: int,
        exclude_order_id: int,
    ) -> int:
        """Cuenta viandas regulares de un sector para una fecha y comida, excluyendo un pedido."""
        count = (
            db.session.query(func.count(RequestDetail.id))
            .join(Order, RequestDetail.order_id == Order.id)
            .filter(
                Order.sector_id == sector_id,
                RequestDetail.meal_date == meal_date,
                RequestDetail.meal_type_id == meal_type_id,
                RequestDetail.condition == "Regular",
                RequestDetail.order_id != exclude_order_id,
            )
            .scalar()
        )
        return count or 0

    @staticmethod
    def count_regular_grouped(
        sector_id: int,
        meal_type_ids: list[int] | set[int],
        start_date: date,
        end_date: date,
        exclude_order_id: int,
    ) -> dict[tuple[date, int], int]:
        """Cuenta viandas regulares del sector agrupadas por fecha y comida en un rango, excluyendo un pedido."""
        if not meal_type_ids:
            return {}

        stmt = (
            select(
                RequestDetail.meal_date,
                RequestDetail.meal_type_id,
                func.count(RequestDetail.id),
            )
            .join(Order, RequestDetail.order_id == Order.id)
            .where(
                Order.sector_id == sector_id,
                RequestDetail.meal_date >= start_date,
                RequestDetail.meal_date <= end_date,
                RequestDetail.meal_type_id.in_(meal_type_ids),
                RequestDetail.condition == "Regular",
                RequestDetail.order_id != exclude_order_id,
            )
            .group_by(RequestDetail.meal_date, RequestDetail.meal_type_id)
        )
        rows = db.session.execute(stmt).all()
        return {(r[0], r[1]): r[2] for r in rows}

    @staticmethod
    def get_existing_assigned_keys(
        personnel_ids: set[int],
        start_date: date,
        end_date: date,
        exclude_order_id: int | None = None,
    ) -> set[tuple[int, date, int]]:
        """Retorna las tuplas (personnel_id, meal_date, meal_type_id) asignadas en el rango."""
        if not personnel_ids:
            return set()

        stmt = select(
            RequestDetail.personnel_id,
            RequestDetail.meal_date,
            RequestDetail.meal_type_id,
        ).where(
            RequestDetail.personnel_id.in_(personnel_ids),
            RequestDetail.meal_date >= start_date,
            RequestDetail.meal_date <= end_date,
        )
        if exclude_order_id is not None:
            stmt = stmt.where(RequestDetail.order_id != exclude_order_id)

        rows = db.session.execute(stmt).all()
        return {(r[0], r[1], r[2]) for r in rows}

    @staticmethod
    def get_existing_assignments_with_sector(
        personnel_ids: set[int],
        dates: list[date],
        exclude_order_id: int | None = None,
    ) -> dict[tuple[int, date, int], dict[str, int | str]]:
        """
        Retorna un mapa (personnel_id, meal_date, meal_type_id) -> {order_id, sector_id, sector_name, meal_type}
        para detectar colisiones entre sectores (ej. Residentes o almuerzos preasignados).
        """
        if not personnel_ids or not dates:
            return {}

        stmt = (
            select(
                RequestDetail.personnel_id,
                RequestDetail.meal_date,
                RequestDetail.meal_type_id,
                Order.id,
                Order.sector_id,
                Sector.name,
                MealType.type,
            )
            .join(Order, RequestDetail.order_id == Order.id)
            .join(Sector, Order.sector_id == Sector.id)
            .join(MealType, RequestDetail.meal_type_id == MealType.id)
            .where(
                RequestDetail.personnel_id.in_(personnel_ids),
                RequestDetail.meal_date.in_(sorted(set(dates))),
            )
        )
        if exclude_order_id is not None:
            stmt = stmt.where(RequestDetail.order_id != exclude_order_id)

        rows = db.session.execute(stmt).all()
        return {
            (r[0], r[1], r[2]): {
                "order_id": r[3],
                "sector_id": r[4],
                "sector_name": r[5],
                "meal_type": r[6],
            }
            for r in rows
        }

    @staticmethod
    def find_by_person_date_meal(personnel_id: int, meal_date: date, meal_type_id: int) -> RequestDetail | None:
        """Busca una vianda por persona, fecha y tipo de comida."""
        stmt = select(RequestDetail).where(
            RequestDetail.personnel_id == personnel_id,
            RequestDetail.meal_date == meal_date,
            RequestDetail.meal_type_id == meal_type_id,
        )
        return db.session.scalar(stmt)

    @staticmethod
    def get_meals_by_sector(
        sector_id: int,
        date_from: date | None = None,
        date_to: date | None = None,
        specific_date: date | None = None
    ) -> list[RequestDetail]:
        """
        Recupera las viandas asociadas a un sector o a su personal con carga impaciente (eager loading)
        de relaciones para optimizar el rendimiento y evitar consultas N+1.
        Soporta filtrado por fecha exacta o por rango de fechas.
        """
        stmt = (
            select(RequestDetail)
            .join(RequestDetail.order)
            .outerjoin(RequestDetail.personnel)
            .options(
                selectinload(RequestDetail.personnel).selectinload(Personnel.personnel_type),
                selectinload(RequestDetail.personnel).selectinload(Personnel.menu_type),
                selectinload(RequestDetail.meal_type),
                selectinload(RequestDetail.menu_type),
                selectinload(RequestDetail.order),
                selectinload(RequestDetail.authorization)
            )
            .where(
                or_(
                    Order.sector_id == sector_id,
                    Personnel.sector_id == sector_id
                )
            )
        )

        # Aplicación atómica de filtros de fecha
        if specific_date is not None:
            stmt = stmt.where(RequestDetail.meal_date == specific_date)
        else:
            if date_from is not None:
                stmt = stmt.where(RequestDetail.meal_date >= date_from)
            if date_to is not None:
                stmt = stmt.where(RequestDetail.meal_date <= date_to)

        # Ordenamiento consistente por fecha, apellido y tipo de comida
        stmt = stmt.order_by(
            RequestDetail.meal_date.asc(),
            Personnel.last_name.asc(),
            RequestDetail.meal_type_id.asc()
        )

        return list(db.session.scalars(stmt).all())

    @staticmethod
    def query_requests_for_summary(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
    ) -> list[RequestDetail]:
        """Consulta viandas cargando relaciones para generación de resúmenes."""
        stmt = (
            select(RequestDetail)
            .join(RequestDetail.order)
            .options(
                selectinload(RequestDetail.meal_type),
                selectinload(RequestDetail.menu_type),
                selectinload(RequestDetail.order).selectinload(Order.sector),
                selectinload(RequestDetail.authorization).selectinload(Authorization.delivery),
            )
        )

        if sector_id is not None:
            stmt = stmt.where(Order.sector_id == sector_id)

        if start_date is not None:
            stmt = stmt.where(RequestDetail.meal_date >= start_date)

        if end_date is not None:
            stmt = stmt.where(RequestDetail.meal_date <= end_date)

        if meal_type_id is not None:
            stmt = stmt.where(RequestDetail.meal_type_id == meal_type_id)

        if menu_type_id is not None:
            stmt = stmt.where(RequestDetail.menu_type_id == menu_type_id)

        return list(db.session.scalars(stmt).all())


