"""Servicio de consolidación y reportes de resúmenes.

Proporciona agregaciones para:
- GET /api/summaries/requests
- GET /api/summaries/authorizations
- GET /api/summaries/deliveries
"""

from datetime import date
from typing import Any

from core.models.request_detail import RequestDetail
from core.services.request_detail_service import RequestDetailService
from core.constants.authorizations import AUTHORIZATION_STATUS_AUTORIZADA


class SummaryService:
    """Lógica de negocio para reportes y resúmenes estadísticos."""

    @staticmethod
    def _query_requests(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
    ) -> list[RequestDetail]:
        """Obtiene las solicitudes a través de RequestDetailService."""
        return RequestDetailService.list_for_summary(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
        )

    @staticmethod
    def get_requests_summary(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
    ) -> dict[str, Any]:
        """GET /api/summaries/requests — totales de viandas pedidas."""
        requests = SummaryService._query_requests(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
        )

        by_meal: dict[str, int] = {}
        by_menu: dict[str, int] = {}
        regular_count = 0
        exception_count = 0

        for r in requests:
            meal_name = r.meal_type.type if r.meal_type else str(r.meal_type_id)
            menu_name = r.menu_type.name if r.menu_type else str(r.menu_type_id)
            by_meal[meal_name] = by_meal.get(meal_name, 0) + 1
            by_menu[menu_name] = by_menu.get(menu_name, 0) + 1
            if r.condition == "Regular":
                regular_count += 1
            else:
                exception_count += 1

        return {
            "total_requested": len(requests),
            "regular": regular_count,
            "exception": exception_count,
            "by_meal": by_meal,
            "by_menu": by_menu,
        }

    @staticmethod
    def get_authorizations_summary(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
    ) -> dict[str, Any]:
        """GET /api/summaries/authorizations — pedidos vs. autorizados con diferencia."""
        requests = SummaryService._query_requests(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
        )

        total_requested = len(requests)
        total_authorized = 0

        by_meal: dict[str, dict[str, int]] = {}
        by_menu: dict[str, dict[str, int]] = {}

        for r in requests:
            meal_name = r.meal_type.type if r.meal_type else str(r.meal_type_id)
            menu_name = r.menu_type.name if r.menu_type else str(r.menu_type_id)
            is_authorized = (
                r.authorization is not None
                and r.authorization.status == AUTHORIZATION_STATUS_AUTORIZADA
            )

            if meal_name not in by_meal:
                by_meal[meal_name] = {"requested": 0, "authorized": 0, "difference": 0}
            by_meal[meal_name]["requested"] += 1

            if menu_name not in by_menu:
                by_menu[menu_name] = {"requested": 0, "authorized": 0, "difference": 0}
            by_menu[menu_name]["requested"] += 1

            if is_authorized:
                total_authorized += 1
                by_meal[meal_name]["authorized"] += 1
                by_menu[menu_name]["authorized"] += 1

        for data in by_meal.values():
            data["difference"] = data["requested"] - data["authorized"]

        for data in by_menu.values():
            data["difference"] = data["requested"] - data["authorized"]

        return {
            "total_requested": total_requested,
            "total_authorized": total_authorized,
            "difference": total_requested - total_authorized,
            "by_meal": by_meal,
            "by_menu": by_menu,
        }

    @staticmethod
    def get_deliveries_summary(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
    ) -> dict[str, Any]:
        """GET /api/summaries/deliveries — autorizados vs. entregados con diferencia."""
        requests = SummaryService._query_requests(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
        )

        authorized_requests = [
            r for r in requests
            if r.authorization is not None
            and r.authorization.status == AUTHORIZATION_STATUS_AUTORIZADA
        ]

        total_authorized = len(authorized_requests)
        total_delivered = 0

        by_meal: dict[str, dict[str, int]] = {}
        by_menu: dict[str, dict[str, int]] = {}

        for r in authorized_requests:
            meal_name = r.meal_type.type if r.meal_type else str(r.meal_type_id)
            menu_name = r.menu_type.name if r.menu_type else str(r.menu_type_id)
            is_delivered = r.authorization.delivery is not None

            if meal_name not in by_meal:
                by_meal[meal_name] = {"authorized": 0, "delivered": 0, "difference": 0}
            by_meal[meal_name]["authorized"] += 1

            if menu_name not in by_menu:
                by_menu[menu_name] = {"authorized": 0, "delivered": 0, "difference": 0}
            by_menu[menu_name]["authorized"] += 1

            if is_delivered:
                total_delivered += 1
                by_meal[meal_name]["delivered"] += 1
                by_menu[menu_name]["delivered"] += 1

        for data in by_meal.values():
            data["difference"] = data["authorized"] - data["delivered"]

        for data in by_menu.values():
            data["difference"] = data["authorized"] - data["delivered"]

        return {
            "total_authorized": total_authorized,
            "total_delivered": total_delivered,
            "difference": total_authorized - total_delivered,
            "by_meal": by_meal,
            "by_menu": by_menu,
        }
