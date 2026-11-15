import os
import traceback
from flask import Flask

env = os.environ.get("FLASK_ENV", os.environ.get("ENVIRONMENT", "development"))

try:
    from web import create_app

    app = create_app(env=env)
except Exception:
    err_tb = traceback.format_exc()
    app = Flask(__name__)

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def debug_error(path):
        matching_keys = {
            k: (v[:6] + "..." if len(v) > 6 else v)
            for k, v in os.environ.items()
            if any(
                w in k
                for w in [
                    "SECRET",
                    "CONFIG",
                    "DATABASE",
                    "DB",
                    "ENV",
                    "VAULT",
                    "GOOGLE",
                ]
            )
        }
        return (
            f"=== DIAGNOSTICO DE BOOT EN PRODUCCION ===\n\n"
            f"ERROR:\n{err_tb}\n\n"
            f"VARIABLES ENCONTRADAS EN OS.ENVIRON:\n{matching_keys}\n",
            500,
            {"Content-Type": "text/plain; charset=utf-8"},
        )

application = app

if __name__ == "__main__":
    # Agregue el use_reloader porque utilizamos Linux.
    app.run(debug=True, use_reloader=False)
