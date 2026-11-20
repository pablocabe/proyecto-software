"""Punto de entrada de la aplicación Flask (admin)."""

import os
from web import create_app

env = os.environ.get("FLASK_ENV", os.environ.get("ENVIRONMENT", "development"))
app = create_app(env=env)
application = app

if __name__ == "__main__":
    # Agregue el use_reloader porque utilizamos Linux.
    app.run(debug=True, use_reloader=False)
