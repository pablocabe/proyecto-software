from flask import Flask
from flask import render_template
from web.handlers.error import not_found, unauthorized, forbidden, internal_server_error, bad_request
from .config import config
from core import database

# env es para definir si el entorno es de desarrollo, testing o producción
# static_folder es para definir la carpeta de archivos estáticos
def create_app(env="development", static_folder="../../static"):
    app = Flask(__name__, static_folder=static_folder)

    app.config.from_object(config[env])

    @app.route('/')
    def home():
        return render_template('home.html')

    app.register_error_handler(400, bad_request)
    app.register_error_handler(401, unauthorized)
    app.register_error_handler(403, forbidden)
    app.register_error_handler(404, not_found)
    app.register_error_handler(500, internal_server_error)


    @app.cli.command('reset-db')
    def reset_db():
        database.reset_db()
        print('Base de datos reiniciada.')

    return app


