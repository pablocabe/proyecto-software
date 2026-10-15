"""Filtros Jinja de la app."""

from datetime import datetime
from zoneinfo import ZoneInfo

from flask import Flask

# Argentina es UTC-3 todo el año; la base guarda el instante en UTC
ZONA_AR = ZoneInfo("America/Argentina/Buenos_Aires")


def hora_ar(fecha: datetime | None) -> str:
    """Convierte un datetime (UTC en la base) a texto en hora de Argentina."""
    # Si el campo viene vacío (p. ej. aún no hay updated_at), no rompemos el template
    if fecha is None:
        return ""
    # astimezone pasa de UTC a hora local; strftime arma el texto para la UI
    return fecha.astimezone(ZONA_AR).strftime("%d/%m/%Y %H:%M")


def register_filters(app: Flask) -> None:
    # Expone hora_ar a Jinja: {{ user.created_at | hora_ar }}
    """Registra los filtros Jinja en la app Flask."""
    app.add_template_filter(hora_ar, name="hora_ar")
