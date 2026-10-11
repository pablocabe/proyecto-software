from datetime import datetime, date, timedelta


def parse_api_date(date_string: str) -> date:
    """
    Convierte un string (ej. '2026-10-19') recibido del JSON en un objeto date de Python.
    """
    return datetime.strptime(date_string, "%Y-%m-%d").date()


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
    if not date_obj:
        return None
    return date_obj.strftime("%Y-%m-%d")


def generate_date_range(start_date: date, end_date: date) -> list[date]:
    """
    Genera una lista de fechas entre dos fechas dadas (inclusive).
    """
    delta = end_date - start_date
    return [start_date + timedelta(days=i) for i in range(delta.days + 1)]