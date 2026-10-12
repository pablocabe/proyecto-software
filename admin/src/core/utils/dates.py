from datetime import datetime, date, timedelta


def parse_api_date(date_string: str) -> date:
    """
    Convierte un string (ej. '2026-10-19') recibido del JSON en un objeto date de Python.
    """
    return datetime.strptime(date_string.strip(), "%Y-%m-%d").date()


def parse_optional_date(date_string: str | None, default: date | None = None) -> date | None:
    """
    Convierte un string opcional en date. Si es None o vacío, retorna el default.
    Lanza ValueError si el formato no es 'YYYY-MM-DD'.
    """
    if not date_string or not date_string.strip():
        return default
    return datetime.strptime(date_string.strip(), "%Y-%m-%d").date()
def parse_optional_date(date_string: str | None) -> date | None:
    """
    Parsea de forma segura un string de fecha opcional. Retorna None si está vacío o es inválido.
    """
    if not date_string:
        return None
    try:
        return datetime.strptime(date_string, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return None


def format_api_date(date_obj: date | None) -> str | None:
    """
    Convierte un objeto date de Python en un string formato 'YYYY-MM-DD' para enviar en el JSON.
    """
    if date_obj is None:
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


def generate_date_range(start_date: date, end_date: date) -> list[date]:
    """
    Genera una lista de fechas entre dos fechas dadas (inclusive).
    """
    delta = end_date - start_date
    return [start_date + timedelta(days=i) for i in range(delta.days + 1)]