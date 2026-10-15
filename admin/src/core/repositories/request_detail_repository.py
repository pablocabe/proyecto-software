"""Repositorio de acceso a datos de solicitudes (viandas individuales)."""

from datetime import date
from sqlalchemy import select, or_, delete
from sqlalchemy.orm import selectinload

from core.database import db
from core.models.request_detail import RequestDetail
from core.models.order import Order
from core.models.personnel import Personnel
from core.models.authorization import Authorization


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


