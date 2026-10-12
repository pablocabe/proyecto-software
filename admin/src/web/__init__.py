import os

from flask import Flask
from flask import jsonify, render_template
from flask_session import Session

from .handlers.error import not_found, unauthorized, forbidden, internal_server_error, bad_request
from .helpers.jinja_filters import register_filters
from .config import config
from core import database
from web.api import register_api

# env es para definir si el entorno es de desarrollo, testing o producción
# static_folder es para definir la carpeta de archivos estáticos
def create_app(env="development", static_folder="../../static"):
    app = Flask(__name__, static_folder=static_folder)

    app.config.from_object(config[env])
    print(f"Configuración cargada: {env}")

    # Más adelante podemos sacar el print de la configuración
    engines = app.config.get('SQLALCHEMY_ENGINES') or {}
    if not engines.get('default'):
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

        if env == "production":
            from core.seeds import run as run_seeds
            run_seeds()

    # Filtros de Jinja (p. ej. hora_ar para mostrar fechas en hora de Argentina)
    register_filters(app)

    from .controllers.auth_controller import auth_bp
    from .controllers.personnel_controller import personnel_bp
    from .controllers.users_controller import users_bp
    from .controllers.sectors_controller import sectors_bp
    from .controllers.orders_controller import orders_bp
    from .controllers.authorization_controller import authorization_api_bp
    from .controllers.authorization_web_controller import authorizations_web_bp
    from .controllers.settings_controller import settings_bp
    from .helpers.auth import login_required
    app.register_blueprint(auth_bp)
    app.register_blueprint(users_bp)
    app.register_blueprint(personnel_bp)
    app.register_blueprint(sectors_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(request_api_bp)
    app.register_blueprint(authorization_api_bp)
    app.register_blueprint(authorizations_web_bp)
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
        if endpoint.startswith("auth."):
            return None
        # Login de API sigue disponible para que un admin pueda autenticarse
        # por otros canales; el resto de /api responde JSON 503.
        if endpoint == "api_auth.login":
            return None
        if not SystemSettingService.is_maintenance():
            return None

        permissions = session.get("permissions") or []
        if "setting_update" in permissions:
            return None

        message = SystemSettingService.get_maintenance_message()
        if request.path.startswith("/api/"):
            return (
                jsonify(
                    {
                        "error": {
                            "code": "maintenance",
                            "message": message,
                        }
                    }
                ),
                503,
            )
        return render_template("maintenance.html", message=message), 503

    @app.route("/")
    @login_required
    def home():
        return render_template("home.html")

    app.register_error_handler(400, bad_request)
    app.register_error_handler(401, unauthorized)
    app.register_error_handler(403, forbidden)
    app.register_error_handler(404, not_found)
    app.register_error_handler(500, internal_server_error)

    @app.cli.command('reset-db')
    def reset_db():
        """Borra y recrea las tablas, y vuelve a cargar los seeds."""
        database.reset_db()
        from core.seeds import run as run_seeds

        run_seeds()
        print('Base de datos reiniciada.')

    @app.cli.command('seed')
    def seed():
        """Carga datos iniciales (roles, permisos, admin). Idempotente."""
        from core.seeds import run as run_seeds

        run_seeds()

    return app


