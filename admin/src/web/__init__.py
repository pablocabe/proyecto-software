
from flask import Flask
from flask import render_template
from src.web.handlers.error import not_found, unauthorized, forbidden, internal_server_error, bad_request   
def create_app(env="development", static_folder=""):
    app = Flask(__name__)

    @app.route('/')
    def home():
        return render_template('home.html')

    app.register_error_handler(400, bad_request)
    app.register_error_handler(401, unauthorized)
    app.register_error_handler(403, forbidden)
    app.register_error_handler(404, not_found)
    app.register_error_handler(500, internal_server_error)    

    return app