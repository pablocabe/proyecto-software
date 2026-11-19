"""Totales de pedidos, autorizaciones y entregas.

Los almuerzos del sector Residentes se cuentan aparte de Regular y Excepción.
"""

from datetime import date, timedelta
from typing import Any

from core.constants.authorizations import (
    AUTHORIZATION_STATUS_AUTORIZADA,
    ORDER_STATUS_CONFIRMADO,
    ORDER_STATUS_EN_REVISION,
    ORDER_STATUSES,
)
from core.exceptions.authorization import AuthorizationBadRequestError
from core.models.request_detail import RequestDetail
from core.services.order_service import OrderService
from core.services.request_detail_service import RequestDetailService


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
    def _kind(req: RequestDetail) -> str:
        """regular, exception o resident.

        El almuerzo del sector Residentes no es Regular ni Excepción, aunque
        el campo condition diga Regular.
        """
        sector = req.order.sector if req.order is not None else None
        sector_name = (sector.name if sector is not None else "").strip().casefold()
        meal_name = (req.meal_type.type if req.meal_type is not None else "").strip()
        if sector_name == "residentes" and meal_name.casefold() == "almuerzo":
            return "resident"
        if req.condition == "Regular":
            return "regular"
        return "exception"

    @staticmethod
    def _matches_condition(req: RequestDetail, condition: str | None) -> bool:
        """None no filtra. Regular y Excepcion dejan afuera al almuerzo de Residentes."""
        if condition is None:
            return True
        return SummaryService._kind(req) == ("regular" if condition == "Regular" else "exception")

    @staticmethod
    def _bump(bucket: dict[str, int], req: RequestDetail) -> None:
        """Incrementa el contador regular/resident/exception según la vianda."""
        kind = SummaryService._kind(req)
        if kind == "regular":
            bucket["regular"] += 1
        elif kind == "resident":
            bucket["resident_lunches"] += 1
        else:
            bucket["exception"] += 1

    @staticmethod
    def _sector_label(req: RequestDetail) -> str:
        """Nombre de sector para UI/CSV; nunca el id interno."""
        if req.order and req.order.sector:
            return req.order.sector.name
        return "Sin sector"

    @staticmethod
    def _meal_label(req: RequestDetail) -> str:
        """Nombre de comida para UI/CSV; nunca el id interno."""
        if req.meal_type is not None:
            return req.meal_type.type
        return "Sin comida"

    @staticmethod
    def _menu_label(req: RequestDetail) -> str:
        """Nombre de menú para UI/CSV; nunca el id interno."""
        if req.menu_type is not None:
            return req.menu_type.name
        return "Sin menú"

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
            return SummaryService._sector_label(req)
        if agrupamiento == "comida":
            return SummaryService._meal_label(req)
        if agrupamiento == "condicion":
            kind = SummaryService._kind(req)
            if kind == "regular":
                return "Regular"
            if kind == "resident":
                return "Residentes"
            return "Excepcion"
        return SummaryService._menu_label(req)

    @staticmethod
    def _is_authorized(req: RequestDetail) -> bool:
        """True si la vianda tiene autorización en estado Autorizada."""
        return (
            req.authorization is not None
            and req.authorization.status == AUTHORIZATION_STATUS_AUTORIZADA
        )

    @staticmethod
    def _normalize_status(status: str | None) -> set[str] | None:
        """Valida y normaliza el filtro de estado de pedido a estados de dominio."""
        if not status or not str(status).strip():
            return None
        st_clean = str(status).strip().lower()
        if st_clean in ("todos", "todas", "all"):
            return None
        if st_clean == "pendiente":
            return {ORDER_STATUS_CONFIRMADO, ORDER_STATUS_EN_REVISION}
        if st_clean in ("en revision", "en revisión"):
            return {ORDER_STATUS_EN_REVISION}
        matched = next((s for s in ORDER_STATUSES if s.lower() == st_clean), None)
        if matched is None:
            raise AuthorizationBadRequestError(
                {
                    "status": (
                        f"Estado inválido '{status}'. Use confirmado, autorizado, "
                        "rechazado, en revisión o pendiente."
                    )
                }
            )
        return {matched}

    @staticmethod
    def _matches_status(
        req: RequestDetail,
        status: str | None,
        *,
        allowed_statuses: set[str] | None = None,
    ) -> bool:
        """Filtra por el estado consolidado del pedido si se suministra."""
        resolved = (
            allowed_statuses
            if allowed_statuses is not None
            else SummaryService._normalize_status(status)
        )
        if resolved is None:
            return True
        if req.order is None:
            return False
        return OrderService.get_order_status(req.order) in resolved

    @staticmethod
    def _select(
        *,
        sector_id: int | None,
        start_date: date | None,
        end_date: date | None,
        meal_type_id: int | None,
        menu_type_id: int | None,
        condition: str | None,
        status: str | None = None,
    ) -> list[RequestDetail]:
        """Consulta viandas y aplica filtros de condición y estado en memoria."""
        allowed_statuses = SummaryService._normalize_status(status)
        rows = SummaryService._query_requests(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
        )
        return [
            row
            for row in rows
            if SummaryService._matches_condition(row, condition)
            and SummaryService._matches_status(row, status, allowed_statuses=allowed_statuses)
        ]

    @staticmethod
    def _build_requests_summary(
        rows: list[RequestDetail],
        *,
        agrupamiento: str | None = None,
    ) -> dict[str, Any]:
        """Arma el JSON de pedidos a partir de viandas ya filtradas."""
        totals = {"regular": 0, "exception": 0, "resident_lunches": 0}

        if agrupamiento is None:
            by_meal: dict[str, int] = {}
            by_menu: dict[str, int] = {}

            for row in rows:
                meal_name = SummaryService._meal_label(row)
                menu_name = SummaryService._menu_label(row)
                by_meal[meal_name] = by_meal.get(meal_name, 0) + 1
                by_menu[menu_name] = by_menu.get(menu_name, 0) + 1
                SummaryService._bump(totals, row)

            return {
                "total_requested": len(rows),
                **totals,
                "by_meal": by_meal,
                "by_menu": by_menu,
            }

        groups_map: dict[str, dict[str, int]] = {}
        for row in rows:
            key = SummaryService._group_key(row, agrupamiento)
            bucket = groups_map.setdefault(
                key,
                {"requested": 0, "regular": 0, "exception": 0, "resident_lunches": 0},
            )
            bucket["requested"] += 1
            SummaryService._bump(bucket, row)
            SummaryService._bump(totals, row)

        return {
            "agrupamiento": agrupamiento,
            "total_requested": len(rows),
            **totals,
            "groups": [{"key": key, **groups_map[key]} for key in sorted(groups_map)],
        }

    @staticmethod
    def _build_authorizations_summary(
        rows: list[RequestDetail],
        *,
        agrupamiento: str | None = None,
    ) -> dict[str, Any]:
        """Arma el JSON de autorizaciones a partir de viandas ya filtradas."""
        totals = {"regular": 0, "exception": 0, "resident_lunches": 0}
        total_requested = len(rows)
        total_authorized = 0

        if agrupamiento is None:
            by_meal: dict[str, dict[str, int]] = {}
            by_menu: dict[str, dict[str, int]] = {}

            for row in rows:
                meal_name = SummaryService._meal_label(row)
                menu_name = SummaryService._menu_label(row)
                is_authorized = SummaryService._is_authorized(row)

                if meal_name not in by_meal:
                    by_meal[meal_name] = {
                        "requested": 0,
                        "authorized": 0,
                        "difference": 0,
                    }
                by_meal[meal_name]["requested"] += 1

                if menu_name not in by_menu:
                    by_menu[menu_name] = {
                        "requested": 0,
                        "authorized": 0,
                        "difference": 0,
                    }
                by_menu[menu_name]["requested"] += 1

                SummaryService._bump(totals, row)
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
                **totals,
                "by_meal": by_meal,
                "by_menu": by_menu,
            }

        groups_map: dict[str, dict[str, int]] = {}
        for row in rows:
            key = SummaryService._group_key(row, agrupamiento)
            bucket = groups_map.setdefault(
                key,
                {
                    "requested": 0,
                    "authorized": 0,
                    "difference": 0,
                    "regular": 0,
                    "exception": 0,
                    "resident_lunches": 0,
                },
            )
            bucket["requested"] += 1
            SummaryService._bump(bucket, row)
            SummaryService._bump(totals, row)
            if SummaryService._is_authorized(row):
                total_authorized += 1
                bucket["authorized"] += 1

        for data in groups_map.values():
            data["difference"] = data["requested"] - data["authorized"]

        return {
            "agrupamiento": agrupamiento,
            "total_requested": total_requested,
            "total_authorized": total_authorized,
            "difference": total_requested - total_authorized,
            **totals,
            "groups": [{"key": key, **groups_map[key]} for key in sorted(groups_map)],
        }

    @staticmethod
    def _build_deliveries_summary(
        rows: list[RequestDetail],
        *,
        agrupamiento: str | None = None,
    ) -> dict[str, Any]:
        """Arma el JSON de entregas a partir de viandas ya filtradas.

        El universo es lo autorizado. Regulares, excepciones y almuerzos de
        Residentes se cuentan dentro de ese universo.
        """
        authorized_rows = [row for row in rows if SummaryService._is_authorized(row)]
        totals = {"regular": 0, "exception": 0, "resident_lunches": 0}
        total_authorized = len(authorized_rows)
        total_delivered = 0

        if agrupamiento is None:
            by_meal: dict[str, dict[str, int]] = {}
            by_menu: dict[str, dict[str, int]] = {}

            for row in authorized_rows:
                meal_name = SummaryService._meal_label(row)
                menu_name = SummaryService._menu_label(row)
                is_delivered = row.authorization.delivery is not None

                if meal_name not in by_meal:
                    by_meal[meal_name] = {
                        "authorized": 0,
                        "delivered": 0,
                        "difference": 0,
                    }
                by_meal[meal_name]["authorized"] += 1

                if menu_name not in by_menu:
                    by_menu[menu_name] = {
                        "authorized": 0,
                        "delivered": 0,
                        "difference": 0,
                    }
                by_menu[menu_name]["authorized"] += 1

                SummaryService._bump(totals, row)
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
                **totals,
                "by_meal": by_meal,
                "by_menu": by_menu,
            }

        groups_map: dict[str, dict[str, int]] = {}
        for row in authorized_rows:
            key = SummaryService._group_key(row, agrupamiento)
            bucket = groups_map.setdefault(
                key,
                {
                    "authorized": 0,
                    "delivered": 0,
                    "difference": 0,
                    "regular": 0,
                    "exception": 0,
                    "resident_lunches": 0,
                },
            )
            bucket["authorized"] += 1
            SummaryService._bump(bucket, row)
            SummaryService._bump(totals, row)
            if row.authorization.delivery is not None:
                total_delivered += 1
                bucket["delivered"] += 1

        for data in groups_map.values():
            data["difference"] = data["authorized"] - data["delivered"]

        return {
            "agrupamiento": agrupamiento,
            "total_authorized": total_authorized,
            "total_delivered": total_delivered,
            "difference": total_authorized - total_delivered,
            **totals,
            "groups": [{"key": key, **groups_map[key]} for key in sorted(groups_map)],
        }

    @staticmethod
    def get_requests_summary(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
        agrupamiento: str | None = None,
        condition: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        """GET /api/summaries/requests — totales de viandas pedidas."""
        rows = SummaryService._select(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
            condition=condition,
            status=status,
        )
        return SummaryService._build_requests_summary(rows, agrupamiento=agrupamiento)

    @staticmethod
    def get_authorizations_summary(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
        agrupamiento: str | None = None,
        condition: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        """GET /api/summaries/authorizations — pedidos vs. autorizados con diferencia."""
        rows = SummaryService._select(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
            condition=condition,
            status=status,
        )
        return SummaryService._build_authorizations_summary(rows, agrupamiento=agrupamiento)

    @staticmethod
    def get_deliveries_summary(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
        agrupamiento: str | None = None,
        condition: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        """GET /api/summaries/deliveries — autorizados vs. entregados con diferencia."""
        rows = SummaryService._select(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
            condition=condition,
            status=status,
        )
        return SummaryService._build_deliveries_summary(rows, agrupamiento=agrupamiento)

    @staticmethod
    def get_overview(
        *,
        sector_id: int | None = None,
        start_date: date | None = None,
        end_date: date | None = None,
        meal_type_id: int | None = None,
        menu_type_id: int | None = None,
        condition: str | None = None,
        status: str | None = None,
        evolution_grouping: str = "dia",
    ) -> dict[str, Any]:
        """Un solo _select para el panel de reportes del portal.

        Devuelve pedidos, autorizaciones, entregas, pedidos por sector y
        evolución temporal. Con 0 pedidos, sector/evolución salen vacíos
        sin volver a consultar la base.
        """
        rows = SummaryService._select(
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_type_id=meal_type_id,
            menu_type_id=menu_type_id,
            condition=condition,
            status=status,
        )
        return {
            "requests": SummaryService._build_requests_summary(rows),
            "authorizations": SummaryService._build_authorizations_summary(rows),
            "deliveries": SummaryService._build_deliveries_summary(rows),
            "by_sector": SummaryService._build_requests_summary(rows, agrupamiento="sector"),
            "evolution": SummaryService._build_requests_summary(
                rows, agrupamiento=evolution_grouping
            ),
        }

    @staticmethod
    def _csv_metric_cells(source: Any) -> dict[str, Any]:
        """Métricas del JSON → columnas CSV en español."""
        if isinstance(source, dict):
            return {
                "pedidas": source.get(
                    "requested", source.get("total_requested", "")
                ),
                "autorizadas": source.get(
                    "authorized", source.get("total_authorized", "")
                ),
                "entregadas": source.get(
                    "delivered", source.get("total_delivered", "")
                ),
                "diferencia": source.get("difference", ""),
                "regulares": source.get("regular", ""),
                "excepciones": source.get("exception", ""),
                "almuerzos_residentes": source.get("resident_lunches", ""),
            }
        return {
            "pedidas": source if source is not None else "",
            "autorizadas": "",
            "entregadas": "",
            "diferencia": "",
            "regulares": "",
            "excepciones": "",
            "almuerzos_residentes": "",
        }

    @staticmethod
    def csv_table(summary: dict[str, Any]) -> tuple[list[str], list[dict[str, Any]]]:
        """Las mismas cifras del JSON, en filas con encabezados en español. La primera es el total."""
        fields = [
            "agrupamiento",
            "tipo",
            "nombre",
            "pedidas",
            "autorizadas",
            "entregadas",
            "diferencia",
            "regulares",
            "excepciones",
            "almuerzos_residentes",
        ]
        agrupamiento = summary.get("agrupamiento") or ""
        rows: list[dict[str, Any]] = [
            {
                "agrupamiento": agrupamiento,
                "tipo": "total",
                "nombre": "",
                **SummaryService._csv_metric_cells(summary),
            }
        ]
        if "groups" in summary:
            for group in summary["groups"]:
                rows.append(
                    {
                        "agrupamiento": agrupamiento,
                        "tipo": "grupo",
                        "nombre": group["key"],
                        **SummaryService._csv_metric_cells(group),
                    }
                )
            return fields, rows
        for label, source in (
            ("comida", summary.get("by_meal", {})),
            ("menú", summary.get("by_menu", {})),
        ):
            for key in sorted(source):
                rows.append(
                    {
                        "agrupamiento": agrupamiento,
                        "tipo": label,
                        "nombre": key,
                        **SummaryService._csv_metric_cells(source[key]),
                    }
                )
        return fields, rows
