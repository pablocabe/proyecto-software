"""Aplicación web Flask del sistema."""

import os

from flask import Flask, redirect, render_template, url_for
from flask_cors import CORS
from flask_session import Session

from .handlers import register_error_handlers
from .helpers.api_errors import api_error
from .helpers.jinja_filters import register_filters
from .config import config
from .logging_config import configure_logging, register_request_logging
from core import database
from web.api import register_api


# env es para definir si el entorno es de desarrollo, testing o producción
# static_folder es para definir la carpeta de archivos estáticos
def create_app(env="development", static_folder="../../static"):
    """Crea y configura la aplicación Flask."""
    app = Flask(__name__, static_folder=static_folder)

    config_class = config[env]
    if hasattr(config_class, "validate"):
        config_class.validate()
    app.config.from_object(config_class)
    # Solo la API. La app privada vive en el mismo origen y no pasa por CORS.
    # PUT está porque pedidos, personal, cupos y autorizaciones lo usan.
    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Content-Type", "Authorization"],  # token Bearer
    )
    configure_logging(app)
    register_request_logging(app)
    app.logger.info("Configuración cargada: %s", env)

    engines = app.config.get("SQLALCHEMY_ENGINES") or {}
    if not engines.get("default"):
        raise RuntimeError(
            f"Falta la URL de la base de datos para el entorno '{env}'. "
            "En producción definí la variable de entorno DATABASE_URL."
        )

    # Sesiones server-side (Flask-Session). El cliente solo guarda el session id.
    Session(app)

    # Cada vez que se levanta el servidor se crean las tablas que falten
    database.init_app(app)
    with app.app_context():
        if os.environ.get("DBUTILS_RESETDB"):
            database.reset_db()
            from core.seeds import run as run_seeds

            run_seeds()
        else:
            database.create_tables()
            # En producción, si no se reseteó la base, asegurar datos iniciales
            if env == "production":
                try:
                    from core.seeds import run as run_seeds

                    run_seeds()
                except Exception as e:
                    app.logger.exception("Aviso al ejecutar seeds en producción: %s", e)
                    database.db.session.rollback()

    # Filtros de Jinja (p. ej. hora_ar para mostrar fechas en hora de Argentina)
    register_filters(app)

    from .controllers.auth_controller import auth_bp
    from .controllers.personnel_controller import personnel_bp
    from .controllers.users_controller import users_bp
    from .controllers.sectors_controller import sectors_bp
    from .controllers.settings_controller import settings_bp
    from .helpers.auth import refresh_session_if_stale

    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(personnel_bp)
    app.register_blueprint(sectors_bp)
    app.register_blueprint(settings_bp)
    register_api(app)

    @app.before_request
    def enforce_maintenance():
        """Si el sitio está en mantenimiento, bloquea a quien no administra ajustes."""
        from flask import request, session

        from core.services.system_setting_service import SystemSettingService

        endpoint = request.endpoint
        if endpoint is None or endpoint == "static":
            return None
        # Preflight CORS: no es operación de negocio. Si OPTIONS recibe 503, el
        # browser reporta error CORS en lugar del mantenimiento real.
        if request.method == "OPTIONS":
            return None
        # Login y logout tienen que seguir disponibles en mantenimiento.
        # El perfil es una pantalla autenticada y sí queda bloqueada.
        if endpoint in ("auth.login", "auth.logout"):
            return None
        # El login de la API (email y Google) sigue abierto. GET /api/configuration
        # tampoco pide token y no entra al 503: el portal lee ahí el mensaje de
        # mantenimiento antes de iniciar sesión. GET /api/health tampoco:
        # el kiosco distingue “API caída” de “sitio en mantenimiento”.
        # El resto de /api responde 503.
        if endpoint in (
            "api_auth.login",
            "api_auth.login_google",
            "api_catalog.get_configuration",
            "api_health.get_health",
        ):
            return None
        if not SystemSettingService.is_maintenance():
            return None

        permissions = session.get("permissions") or []
        if "setting_update" in permissions:
            return None

        message = SystemSettingService.get_maintenance_message()
        if request.path.startswith("/api/"):
            return api_error("maintenance", message, 503)
        return render_template("maintenance.html", message=message), 503

    @app.route("/")
    def home():
        """Página de inicio."""
        if not refresh_session_if_stale():
            return redirect(url_for("auth.login"))
        return render_template("home.html")

    register_error_handlers(app)

    @app.cli.command("reset-db")
    def reset_db():
        """Borra y recrea las tablas, y vuelve a cargar los seeds."""
        database.reset_db()
        from core.seeds import run as run_seeds

        run_seeds()
        print("Base de datos reiniciada.")

    @app.cli.command("seed")
    def seed():
        """Carga datos iniciales (roles, permisos, admin). Idempotente."""
        from core.seeds import run as run_seeds

        run_seeds()

    return app
