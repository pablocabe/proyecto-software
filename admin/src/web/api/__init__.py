"""Blueprints JSON de la API (/api/...)."""

from flask import Flask
from .request_controller import request_api_bp
from .order_controller import orders_api_bp
from .auth import auth_api_bp
from .catalog import catalog_api_bp
from .sectors import sectors_api_bp
from .personnel import personnel_api_bp

__all__ = [
    "register_api",
    "request_api_bp",
    "orders_api_bp",
    "auth_api_bp",
    "catalog_api_bp",
    "sectors_api_bp",
    "personnel_api_bp",
]


def register_api(app: Flask) -> None:
    """Registra todos los blueprints de la API en la application factory."""
    from web.api.auth import auth_api_bp
    from web.api.catalog import catalog_api_bp
    from web.api.personnel import personnel_api_bp, sector_personnel_api_bp
    from web.api.sectors import sectors_api_bp

    app.register_blueprint(auth_api_bp)
    app.register_blueprint(catalog_api_bp)
    app.register_blueprint(sectors_api_bp)
    app.register_blueprint(personnel_api_bp)
    app.register_blueprint(sector_personnel_api_bp)
    app.register_blueprint(personnel_api_bp)
    app.register_blueprint(request_api_bp)
    app.register_blueprint(orders_api_bp)
