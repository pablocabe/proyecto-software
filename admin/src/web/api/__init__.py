from .request_controller import request_api_bp
from .order_controller import orders_api_bp

__all__ = ["request_api_bp", "orders_api_bp"]

"""Blueprints JSON de la API (/api/...)."""

from flask import Flask


def register_api(app: Flask) -> None:
    """Registra todos los blueprints de la API en la application factory."""
    from web.api.auth import auth_api_bp
    from web.api.catalog import catalog_api_bp
    from web.api.sectors import sectors_api_bp

    app.register_blueprint(auth_api_bp)
    app.register_blueprint(catalog_api_bp)
    app.register_blueprint(sectors_api_bp)
