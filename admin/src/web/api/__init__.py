"""Blueprints JSON de la API (/api/...)."""

from flask import Flask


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
