"""Repositorio de acceso a datos de autorizaciones."""

from datetime import date
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from core.database import db
from core.models.authorization import Authorization
from core.models.order import Order
from core.models.request_detail import RequestDetail
from core.models.personnel import Personnel
from core.models.delivery import Delivery
from core.constants.authorizations import AUTHORIZATION_STATUS_AUTORIZADA


class AuthorizationRepository:
    """Repositorio para la entidad Authorization.

    Maneja exclusivamente las operaciones de base de datos con SQLAlchemy (sin lógica de negocio).
    """

    @staticmethod
    def save_all_with_flush(authorizations: list[Authorization]) -> list[Authorization]:
        """Sincroniza un lote de autorizaciones dentro de la transacción activa (flush)."""
        db.session.add_all(authorizations)
        db.session.flush()
        return authorizations

    @staticmethod
    def commit() -> None:
        """Confirma la transacción actual en la base de datos."""
        db.session.commit()

    @staticmethod
    def rollback() -> None:
        """Revierte la transacción actual en la base de datos."""
        db.session.rollback()

    @staticmethod
    def exists_for_authorizer(user_id: int) -> bool:
        """True si el usuario firmó al menos una autorización."""
        return (
            db.session.scalar(
                select(Authorization.id).where(Authorization.authorizer_id == user_id).limit(1)
            )
            is not None
        )

    @staticmethod
    def get_authorized_meals(
        *,
        specific_date: date | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        dni: str | None = None,
        name: str | None = None,
        sector_id: int | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
        condition: str | None = None,
        person_id: int | None = None,
        pending_only: bool = False,
        page: int | None = None,
        per_page: int | None = None,
    ) -> tuple[list[RequestDetail], int]:
        """Consulta viandas que cuenten con autorización en estado 'Autorizada'.

        Utilizado para verificación en Comedor y Servicio de Alimentación (GET
        /api/authorized-meals).
        `specific_date` es un día. `start_date` y `end_date` son el rango del CSV.
        Con `page`/`per_page` pagina en SQL; sin ellos devuelve el listado completo.
        Carga de forma anticipada las relaciones necesarias para evitar N+1 queries.
        """
        stmt = (
            select(RequestDetail)
            .join(RequestDetail.authorization)
            .join(RequestDetail.personnel)
            .outerjoin(Delivery, Delivery.authorization_id == Authorization.id)
            .options(
                selectinload(RequestDetail.personnel).selectinload(Personnel.sector),
                selectinload(RequestDetail.meal_type),
                selectinload(RequestDetail.menu_type),
                selectinload(RequestDetail.order).selectinload(Order.sector),
                selectinload(RequestDetail.authorization).selectinload(Authorization.delivery),
                selectinload(RequestDetail.authorization).selectinload(Authorization.authorizer),
            )
            .where(Authorization.status == AUTHORIZATION_STATUS_AUTORIZADA)
        )

        if specific_date is not None:
            stmt = stmt.where(RequestDetail.meal_date == specific_date)

        if start_date is not None:
            stmt = stmt.where(RequestDetail.meal_date >= start_date)

        if end_date is not None:
            stmt = stmt.where(RequestDetail.meal_date <= end_date)

        if person_id is not None:
            stmt = stmt.where(RequestDetail.personnel_id == person_id)

        if dni:
            # Match exacto: el kiosco busca un DNI completo (7 u 8 dígitos).
            # ILIKE %dni% mezclaba personas (p. ej. 1234567 ⊆ 12345678).
            stmt = stmt.where(Personnel.dni == dni.strip())

        if name:
            clean_name = name.strip()
            stmt = stmt.where(
                (Personnel.first_name.ilike(f"%{clean_name}%"))
                | (Personnel.last_name.ilike(f"%{clean_name}%"))
            )

        if sector_id is not None:
            # Sector del pedido (residentes sin sector; personal que rotó).
            stmt = stmt.join(RequestDetail.order).where(Order.sector_id == sector_id)

        if meal_type_id is not None:
            stmt = stmt.where(RequestDetail.meal_type_id == meal_type_id)

        if menu_type_id is not None:
            stmt = stmt.where(RequestDetail.menu_type_id == menu_type_id)

        if condition is not None:
            stmt = stmt.where(RequestDetail.condition == condition)

        if pending_only:
            stmt = stmt.where(Delivery.id.is_(None))

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = db.session.scalar(count_stmt) or 0

        stmt = stmt.order_by(
            RequestDetail.meal_date.asc(),
            Personnel.last_name.asc(),
            RequestDetail.meal_type_id.asc(),
        )

        if page is not None and per_page is not None:
            page = max(1, page)
            per_page = max(1, per_page)
            stmt = stmt.offset((page - 1) * per_page).limit(per_page)

        return list(db.session.scalars(stmt).all()), total
