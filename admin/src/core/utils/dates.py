"""Utilidades para parseo y formateo de fechas."""

from datetime import datetime, date, time, timedelta, timezone
from zoneinfo import ZoneInfo

from core.constants.orders import (
    PERIODICITY_DAILY,
    PERIODICITY_MONTHLY,
    PERIODICITY_WEEKLY,
)

ZONA_AR = ZoneInfo("America/Argentina/Buenos_Aires")


def today_ar() -> date:
    """Retorna la fecha actual en la zona horaria de Argentina."""
    return datetime.now(ZONA_AR).date()


def parse_optional_date(date_string: str | None, default: date | None = None) -> date | None:
    """
    Convierte un string opcional en date. Si es None o vacío, retorna el default.
    Lanza ValueError si el formato no es 'YYYY-MM-DD'.
    """
    if not date_string or not str(date_string).strip():
        return default
    return datetime.strptime(str(date_string).strip(), "%Y-%m-%d").date()


def format_clock(value: time) -> str:
    """Hora de reloj en HH:MM, sin segundos. La usan Ajustes y la API."""
    return value.strftime("%H:%M")


def format_api_date(date_obj: date | None) -> str | None:
    """
    Convierte un objeto date de Python en un string formato 'YYYY-MM-DD' para enviar en el JSON.
    """
    if not date_obj:
        return None
    return date_obj.strftime("%Y-%m-%d")


def format_iso_datetime(dt_obj: datetime | None) -> str | None:
    """
    Convierte un datetime con timezone a string ISO 8601. Retorna None si es None.
    """
    if dt_obj is None:
        return None
    return dt_obj.isoformat()


def normalize_utc(dt_obj: datetime) -> datetime:
    """Normaliza un objeto datetime a UTC con zona horaria explícita."""
    if dt_obj.tzinfo is None:
        return dt_obj.replace(tzinfo=timezone.utc)
    return dt_obj.astimezone(timezone.utc)


def parse_iso_datetime(value: str | datetime) -> datetime:
    """
    Convierte un string ISO 8601 (incluyendo sufijo 'Z') o un datetime en un datetime UTC.
    Lanza ValueError si el formato es inválido.
    """
    if isinstance(value, datetime):
        return normalize_utc(value)
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Formato de fecha y hora ISO inválido.")
    cleaned = value.strip()
    if cleaned.endswith("Z"):
        cleaned = f"{cleaned[:-1]}+00:00"
    return normalize_utc(datetime.fromisoformat(cleaned))


def same_instant_ms(first: datetime, second: datetime) -> bool:
    """
    Compara dos marcas de tiempo en UTC con resolución de milisegundos
    (compatible con clientes JavaScript que serializan con Date.toISOString()).
    """
    first_ms = int(round(normalize_utc(first).timestamp() * 1000))
    second_ms = int(round(normalize_utc(second).timestamp() * 1000))
    return first_ms == second_ms


def next_monotonic_utc(previous: datetime | None = None) -> datetime:
    """
    Retorna la fecha y hora actual en UTC garantizando un avance mínimo de 1 ms
    respecto a `previous` para el control de concurrencia optimista.
    """
    now_utc = datetime.now(timezone.utc)
    if previous is not None:
        min_next = normalize_utc(previous) + timedelta(milliseconds=1)
        if now_utc < min_next:
            return min_next
    return now_utc


def generate_date_range(start_date: date, end_date: date) -> list[date]:
    """
    Genera una lista de fechas entre dos fechas dadas (inclusive).
    """
    delta = end_date - start_date
    return [start_date + timedelta(days=i) for i in range(delta.days + 1)]


# Tope alineado con Reportes del portal (`validateDateRange` → 366 días inclusive).
MAX_QUERY_RANGE_DAYS = 366


def date_range_day_count(start_date: date, end_date: date) -> int:
    """Cantidad de días del rango inclusive (mismo día → 1)."""
    return (end_date - start_date).days + 1


def date_range_exceeds_max(
    start_date: date,
    end_date: date,
    max_days: int = MAX_QUERY_RANGE_DAYS,
) -> bool:
    """True si el rango inclusive supera el tope (p. ej. summaries / resident-lunches)."""
    return date_range_day_count(start_date, end_date) > max_days


def period_range_is_valid(periodicity: str, start_date: date, end_date: date) -> bool:
    """True si el rango encaja con la periodicidad declarada (enunciado: fecha o rango).

    - diaria: un solo día
    - semanal: como máximo 7 días corridos (el cliente manda el rango; la UI excluye francos)
    - mensual: ambas fechas del mismo mes calendario
    """
    if start_date > end_date:
        return False
    if periodicity == PERIODICITY_DAILY:
        return start_date == end_date
    if periodicity == PERIODICITY_WEEKLY:
        return (end_date - start_date).days <= 6
    if periodicity == PERIODICITY_MONTHLY:
        return start_date.year == end_date.year and start_date.month == end_date.month
    return False
