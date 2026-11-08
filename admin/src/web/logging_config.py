"""Logging de la aplicación.

Se configura una vez en ``create_app``. Los eventos de login y logout se
escriben en los controladores de auth. El resto de los rechazos (4xx y 5xx)
entra por ``after_request``, sin un logger en cada ``except``.
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from flask import Flask, g, request, session

from web.helpers.auth import SESSION_USER_ID

logger = logging.getLogger(__name__)

LOG_FORMAT = "%(asctime)s %(levelname)s [%(name)s] %(message)s"
LOG_MAX_BYTES = 1_000_000
LOG_BACKUP_COUNT = 3

_configured = False


def safe_email(value: object) -> str:
    """Email apto para el log: sin saltos de línea y acotado.

    Devuelve ``-`` si no es un string usable. Nunca incluye la contraseña.
    """
    if not isinstance(value, str):
        return "-"
    cleaned = value.replace("\r", "").replace("\n", "").strip()
    if not cleaned:
        return "-"
    return cleaned[:200]


def configure_logging(app: Flask) -> None:
    """Adjunta consola y ``admin/logs/app.log`` al logger raíz.

    En testing no abre archivo: el log de desarrollo no se mezcla con pytest.
    Si ``create_app`` corre más de una vez en el mismo proceso, no duplica
    handlers.
    """
    global _configured
    if app.testing or _configured:
        return

    log_dir = Path(__file__).resolve().parents[2] / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(LOG_FORMAT)
    stream = logging.StreamHandler()
    stream.setFormatter(formatter)
    file_handler = RotatingFileHandler(
        log_dir / "app.log",
        maxBytes=LOG_MAX_BYTES,
        backupCount=LOG_BACKUP_COUNT,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(stream)
    root.addHandler(file_handler)
    _configured = True
    logger.info("Logging configurado archivo=%s", log_dir / "app.log")


def _actor_label() -> str:
    """Quién disparó la respuesta: usuario de API, de sesión, o anónimo.

    En ``/api/*`` no se usa la sesión de la app privada. Un 401 de token
    inválido queda como ``anonimo``, no como el usuario que casualmente
    tenga cookie en el mismo navegador.
    """
    if request.path.startswith("/api/"):
        api_user = getattr(g, "api_user", None)
        user_id = getattr(api_user, "id", None)
        if user_id is None:
            return "anonimo"
        return f"api:{user_id}"

    try:
        user_id = session.get(SESSION_USER_ID)
    except Exception:
        return "anonimo"
    if user_id is None:
        return "anonimo"
    return f"web:{user_id}"


def register_request_logging(app: Flask) -> None:
    """Registra el ``after_request`` que anota respuestas 4xx y 5xx.

    Cubre los rechazos que un controlador atrapa y convierte en JSON o
    HTML (validación de modales, 401, 403, 409). No mira el cuerpo: ahí
    puede venir una contraseña.
    """

    @app.after_request
    def log_client_and_server_errors(response):
        """Loguea respuestas 4xx/5xx sin inspeccionar el cuerpo."""
        status = response.status_code
        if status < 400 or request.path.startswith("/static/"):
            return response
        level = logging.ERROR if status >= 500 else logging.WARNING
        logging.getLogger("web.access").log(
            level,
            "respuesta %s %s %s user=%s",
            status,
            request.method,
            request.path,
            _actor_label(),
        )
        return response
