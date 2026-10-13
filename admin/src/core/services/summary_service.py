"""Servicio de consolidación y reportes de resúmenes.

Proporciona agregaciones para:
- GET /api/summaries/requests
- GET /api/summaries/authorizations
- GET /api/summaries/deliveries
"""

from datetime import date, timedelta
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
    def _group_key(req: RequestDetail, agrupamiento: str) -> str:
        """Clave de agrupamiento a partir de una vianda ya cargada."""
        if agrupamiento == "dia":
            return req.meal_date.isoformat()
        if agrupamiento == "semana":
            monday = req.meal_date - timedelta(days=req.meal_date.weekday())
            return monday.isoformat()
        if agrupamiento == "mes":
            return f"{req.meal_date.year:04d}-{req.meal_date.month:02d}"
        if agrupamiento == "sector":
            if req.order and req.order.sector:
                return req.order.sector.name
            if req.order is not None:
                return str(req.order.sector_id)
            return ""
        if agrupamiento == "comida":
            return req.meal_type.type if req.meal_type else str(req.meal_type_id)
        # menu
        return req.menu_type.name if req.menu_type else str(req.menu_type_id)

    @staticmethod
    def _is_authorized(req: RequestDetail) -> bool:
        return (
            req.authorization is not None
            and req.authorization.status == AUTHORIZATION_STATUS_AUTORIZADA
        )

    @staticmethod
    def get_requests_summary(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
        agrupamiento: str | None = None,
    ) -> dict[str, Any]:
        """GET /api/summaries/requests — totales de viandas pedidas."""
        requests = SummaryService._query_requests(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
        )

        regular_count = 0
        exception_count = 0

        if agrupamiento is None:
            by_meal: dict[str, int] = {}
            by_menu: dict[str, int] = {}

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

        groups_map: dict[str, dict[str, int]] = {}
        for r in requests:
            key = SummaryService._group_key(r, agrupamiento)
            bucket = groups_map.setdefault(key, {"requested": 0, "regular": 0, "exception": 0})
            bucket["requested"] += 1
            if r.condition == "Regular":
                bucket["regular"] += 1
                regular_count += 1
            else:
                bucket["exception"] += 1
                exception_count += 1

        return {
            "agrupamiento": agrupamiento,
            "total_requested": len(requests),
            "regular": regular_count,
            "exception": exception_count,
            "groups": [
                {"key": key, **groups_map[key]}
                for key in sorted(groups_map)
            ],
        }

    @staticmethod
    def get_authorizations_summary(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
        agrupamiento: str | None = None,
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

        if agrupamiento is None:
            by_meal: dict[str, dict[str, int]] = {}
            by_menu: dict[str, dict[str, int]] = {}

            for r in requests:
                meal_name = r.meal_type.type if r.meal_type else str(r.meal_type_id)
                menu_name = r.menu_type.name if r.menu_type else str(r.menu_type_id)
                is_authorized = SummaryService._is_authorized(r)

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

        groups_map: dict[str, dict[str, int]] = {}
        for r in requests:
            key = SummaryService._group_key(r, agrupamiento)
            bucket = groups_map.setdefault(
                key, {"requested": 0, "authorized": 0, "difference": 0}
            )
            bucket["requested"] += 1
            if SummaryService._is_authorized(r):
                total_authorized += 1
                bucket["authorized"] += 1

        for data in groups_map.values():
            data["difference"] = data["requested"] - data["authorized"]

        return {
            "agrupamiento": agrupamiento,
            "total_requested": total_requested,
            "total_authorized": total_authorized,
            "difference": total_requested - total_authorized,
            "groups": [
                {"key": key, **groups_map[key]}
                for key in sorted(groups_map)
            ],
        }

    @staticmethod
    def get_deliveries_summary(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
        agrupamiento: str | None = None,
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
            if SummaryService._is_authorized(r)
        ]

        total_authorized = len(authorized_requests)
        total_delivered = 0

        if agrupamiento is None:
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

        groups_map: dict[str, dict[str, int]] = {}
        for r in authorized_requests:
            key = SummaryService._group_key(r, agrupamiento)
            bucket = groups_map.setdefault(
                key, {"authorized": 0, "delivered": 0, "difference": 0}
            )
            bucket["authorized"] += 1
            if r.authorization.delivery is not None:
                total_delivered += 1
                bucket["delivered"] += 1

        for data in groups_map.values():
            data["difference"] = data["authorized"] - data["delivered"]

        return {
            "agrupamiento": agrupamiento,
            "total_authorized": total_authorized,
            "total_delivered": total_delivered,
            "difference": total_authorized - total_delivered,
            "groups": [
                {"key": key, **groups_map[key]}
                for key in sorted(groups_map)
            ],
        }
