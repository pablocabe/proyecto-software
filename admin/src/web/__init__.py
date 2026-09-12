from flask import Flask

def create_app(env="development", static_foulder=""):
    app = Flask(__name__)

    @app.route('/')
    def home():
        return 'Hello, World!'

    return app