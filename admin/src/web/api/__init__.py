"""Blueprints JSON de la API (/api/...)."""

from flask import Flask
from .request_controller import request_api_bp
from .order_controller import orders_api_bp
from .auth import auth_api_bp
from .catalog import catalog_api_bp
from .sectors import sectors_api_bp
from .personnel import personnel_api_bp, sector_personnel_api_bp
from .quotas import quotas_api_bp
from .authorizations import authorizations_api_bp
from .deliveries import deliveries_api_bp
from .summaries import summaries_api_bp

__all__ = [
    "register_api",
    "request_api_bp",
    "orders_api_bp",
    "auth_api_bp",
    "catalog_api_bp",
    "sectors_api_bp",
    "personnel_api_bp",
    "sector_personnel_api_bp",
    "quotas_api_bp",
    "authorizations_api_bp",
    "deliveries_api_bp",
    "summaries_api_bp",
]


def register_api(app: Flask) -> None:
    """Registra todos los blueprints de la API en la application factory."""
    app.register_blueprint(auth_api_bp)
    app.register_blueprint(catalog_api_bp)
    app.register_blueprint(sectors_api_bp)
    app.register_blueprint(personnel_api_bp)
    app.register_blueprint(sector_personnel_api_bp)
    app.register_blueprint(quotas_api_bp)
    app.register_blueprint(request_api_bp)
    app.register_blueprint(orders_api_bp)
    app.register_blueprint(authorizations_api_bp)
    app.register_blueprint(deliveries_api_bp)
    app.register_blueprint(summaries_api_bp)
