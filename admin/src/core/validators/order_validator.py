"""DTOs de creación, edición y filtros de pedidos."""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator
from pydantic_core import PydanticCustomError

from core.constants.authorizations import ORDER_STATUSES
from core.utils.dates import parse_optional_date


def _parse_date_field(value: Any) -> date | None:
    """Acepta date o string YYYY-MM-DD; vacío → None; inválido → date_format."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return parse_optional_date(str(value))
    except (TypeError, ValueError) as exc:
        raise PydanticCustomError(
            "date_format",
            "Date must be YYYY-MM-DD",
        ) from exc


def _positive_int(value: Any, error_type: str, message: str) -> int:
    """Parsea un entero > 0 o lanza PydanticCustomError."""
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise PydanticCustomError(error_type, message) from exc
    if parsed <= 0:
        raise PydanticCustomError(error_type, message)
    return parsed


class OrderCreateDTO(BaseModel):
    """Datos del Pedido (Order) que el service necesita para persistir la cabecera."""

    service_chief_id: int = Field(gt=0)
    sector_id: int = Field(gt=0)
    load_date: date


class OrderListQueryDTO(BaseModel):
    """Filtros de query de GET /api/requests."""

    start_date: date | None = None
    end_date: date | None = None
    status: str | None = None
    meal_type_id: int | None = Field(default=None, gt=0)
    menu_type_id: int | None = Field(default=None, gt=0)
    page: int = Field(default=1, ge=1)
    per_page: int | None = Field(default=None, ge=1)

    @field_validator("start_date", "end_date", mode="before")
    @classmethod
    def parse_dates(cls, value: Any) -> date | None:
        """Parsea fechas de query; formato inválido → ValidationError."""
        return _parse_date_field(value)

    @field_validator("status", mode="before")
    @classmethod
    def empty_status_is_none(cls, value: Any) -> Any:
        """Query vacía no filtra por estado."""
        if isinstance(value, str) and value.strip() == "":
            return None
        return value

    @field_validator("status")
    @classmethod
    def validate_status(cls, value: str | None) -> str | None:
        """Solo acepta los estados de pedido del dominio (sin importar mayúsculas)."""
        if value is None:
            return None
        cleaned = value.strip()
        for allowed in ORDER_STATUSES:
            if allowed.lower() == cleaned.lower():
                return allowed
        raise PydanticCustomError(
            "status_invalid",
            "Status must be one of the allowed order statuses",
        )

    @field_validator("meal_type_id", "menu_type_id", "page", "per_page", mode="before")
    @classmethod
    def empty_int_is_none(cls, value: Any) -> Any:
        """Query vacía o ausente no fuerza el campo."""
        if value is None or value == "":
            return None
        return value


class OrderPayloadDTO(BaseModel):
    """Cuerpo de POST/PUT /api/requests: fechas y detalle nominado por comida.

    Acepta `meal_data` ({meal_type_id: [person_id, ...]}) o la lista `requests`
    con `meal_type_id` + `person_id`/`personnel_id`. Las fechas aceptan
    `start_date`/`end_date` o el alias `date`/`fecha`.
    """

    start_date: date | None = None
    end_date: date | None = None
    excluded_dates: list[date] = Field(default_factory=list)
    meal_data: dict[str, list[int]] = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def normalize_payload(cls, data: Any) -> Any:
        """Normaliza aliases de fecha, exclusiones, meal_data y requests."""
        if not isinstance(data, dict):
            return data

        payload = dict(data)
        raw_single = payload.get("date") or payload.get("fecha")
        raw_start = payload.get("start_date") or raw_single
        raw_end = payload.get("end_date") or raw_single or raw_start

        payload["start_date"] = _parse_date_field(raw_start)
        payload["end_date"] = _parse_date_field(raw_end)

        raw_excluded = payload.get("excluded_dates") or []
        if not isinstance(raw_excluded, list):
            raise PydanticCustomError(
                "excluded_dates_type",
                "excluded_dates must be a list of YYYY-MM-DD dates",
            )
        payload["excluded_dates"] = [
            parsed
            for item in raw_excluded
            if (parsed := _parse_date_field(item)) is not None
        ]

        meal_data = payload.get("meal_data")
        raw_requests = payload.get("requests")
        if meal_data is None and raw_requests is None:
            payload["meal_data"] = {}
            return payload

        if meal_data is not None and not isinstance(meal_data, dict):
            raise PydanticCustomError(
                "meal_data_type",
                "meal_data must be an object mapping meal_type_id to person_id lists",
            )

        normalized: dict[str, list[int]] = {}

        if isinstance(meal_data, dict):
            for raw_meal_id, person_ids in meal_data.items():
                meal_type_id = _positive_int(
                    raw_meal_id,
                    "meal_type_id_invalid",
                    "meal_type_id keys must be positive integers",
                )
                if not isinstance(person_ids, list):
                    raise PydanticCustomError(
                        "person_ids_type",
                        "Each meal_data value must be a list of person_id integers",
                    )
                parsed_ids: list[int] = []
                for raw_pid in person_ids:
                    pid = _positive_int(
                        raw_pid,
                        "person_id_invalid",
                        "person_id values must be positive integers",
                    )
                    if pid not in parsed_ids:
                        parsed_ids.append(pid)
                if parsed_ids:
                    normalized[str(meal_type_id)] = parsed_ids

        if raw_requests is not None:
            if not isinstance(raw_requests, list):
                raise PydanticCustomError(
                    "requests_type",
                    "requests must be a list of objects",
                )
            request_dates: list[date] = []
            for index, item in enumerate(raw_requests):
                if not isinstance(item, dict):
                    raise PydanticCustomError(
                        "request_item_type",
                        "Each requests item must be an object",
                    )
                meal_type_id = _positive_int(
                    item.get("meal_type_id"),
                    "meal_type_id_invalid",
                    f"requests[{index}].meal_type_id must be a positive integer",
                )
                person_id = _positive_int(
                    item.get("person_id", item.get("personnel_id")),
                    "person_id_invalid",
                    f"requests[{index}].person_id must be a positive integer",
                )
                bucket = normalized.setdefault(str(meal_type_id), [])
                if person_id not in bucket:
                    bucket.append(person_id)

                if item.get("meal_date") is not None:
                    parsed = _parse_date_field(item.get("meal_date"))
                    if parsed is not None:
                        request_dates.append(parsed)

            if request_dates:
                if payload.get("start_date") is None:
                    payload["start_date"] = min(request_dates)
                if payload.get("end_date") is None:
                    payload["end_date"] = max(request_dates)

        payload["meal_data"] = normalized
        return payload
