"""Configuraciones de la aplicación web por entorno."""

import os
from datetime import timedelta

from cachelib import FileSystemCache


class Config:
    """Configuración base compartida por todos los entornos."""

    # Si no existe SECRET_KEY se usa un default local (≥32 bytes para HS256/JWT).
    # En producción siempre definir SECRET_KEY (o CONFIG_SYSTEM_SECRET_KEY desde Vault).
    SECRET_KEY = os.environ.get(
        "CONFIG_SYSTEM_SECRET_KEY",
        os.environ.get(
            "SECRET_KEY",
            "dev-only-change-me-hospital-ludovica-32b",
        ),
    )
    TESTING = False

    # Flask-Session (server-side). 'filesystem' está deprecado; usar cachelib.
    SESSION_TYPE = "cachelib"
    # Cada sesión es un archivo en flask_session/ (máximo 500)
    SESSION_CACHELIB = FileSystemCache(cache_dir="flask_session", threshold=500)
    SESSION_PERMANENT = True
    # Duración de la sesión permanente (1 hora)
    PERMANENT_SESSION_LIFETIME = timedelta(hours=1)
    # Javascript no puede leer la cookie (protección ante XSS)
    SESSION_COOKIE_HTTPONLY = True
    # No se envía la cookie desde formularios de otros sitios (anti CSRF)
    SESSION_COOKIE_SAMESITE = "Lax"
    # En desarrollo (HTTP) False; en producción se sobrescribe a True.
    SESSION_COOKIE_SECURE = False

    # JWT para la API (/api/*). Misma SECRET_KEY salvo que se defina JWT_SECRET_KEY.
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY") or SECRET_KEY
    JWT_ALGORITHM = "HS256"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)
    # iss: quién emite el token. aud: para qué API es. La API rechaza otro par.
    JWT_ISSUER = "ludovica-admin"
    JWT_AUDIENCE = "ludovica-api"

    # Google Identity Services (OAuth 2.0 Client ID para POST /api/auth/google).
    GOOGLE_CLIENT_ID = os.environ.get(
        "CONFIG_SYSTEM_GOOGLE_CLIENT_ID",
        os.environ.get("GOOGLE_CLIENT_ID", ""),
    )


# Las siguientes clases heredan de Config
class DevelopmentConfig(Config):
    """Configuración del entorno de desarrollo."""

    TESTING = False
    DB_USER = os.environ.get("DB_USER", "admin")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "admin")
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = os.environ.get("DB_PORT", "5432")
    DB_NAME = os.environ.get("DB_NAME", "ludovica")
    # DB_URI = 'postgresql+psycopg://postgres:postgres@localhost:5432/mydatabase'
    SQLALCHEMY_ENGINES = {
        # Se podría poner de forma plana pero es mejor usar variables de entorno para evitar
        # hardcodear las credenciales
        "default": f"postgresql+psycopg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    }
    # En desarrollo cualquier origen puede llamar a la API.
    CORS_ORIGINS = "*"


class ProductionConfig(Config):
    """Configuración del entorno de producción."""

    SESSION_COOKIE_SECURE = True
    # En producción SECRET_KEY no debe heredar el default de desarrollo.
    # Lee SECRET_KEY directa o CONFIG_SYSTEM_SECRET_KEY inyectada desde Vault.
    SECRET_KEY = os.environ.get("CONFIG_SYSTEM_SECRET_KEY") or os.environ.get("SECRET_KEY")
    SQLALCHEMY_ENGINES = {"default": os.environ.get("DATABASE_URL")}
    # Origen del portal Vue (browser), no el de admin/API.
    # API:  https://admin-grupo11.proyecto2026.linti.unlp.edu.ar
    # Front: https://grupo11.proyecto2026.linti.unlp.edu.ar
    # Sin barra final. Con "*" cualquier sitio podría usar la API.
    CORS_ORIGINS = ["https://grupo11.proyecto2026.linti.unlp.edu.ar"]

    @classmethod
    def validate(cls):
        """Valida que las variables críticas de producción existan y sean seguras (Fail-Fast al boot)."""
        cls.SECRET_KEY = (
            os.environ.get("CONFIG_SYSTEM_SECRET_KEY")
            or os.environ.get("SECRET_KEY")
            or os.environ.get("VAULT_SECRET_KEY")
            or cls.SECRET_KEY
        )
        cls.SQLALCHEMY_ENGINES = {
            "default": (
                os.environ.get("DATABASE_URL")
                or os.environ.get("DATABASE_DATABASE_URL")
                or (cls.SQLALCHEMY_ENGINES or {}).get("default")
            )
        }
        if not cls.SECRET_KEY or cls.SECRET_KEY == "dev-only-change-me-hospital-ludovica-32b":
            raise RuntimeError(
                "En producción es obligatorio definir la variable de entorno SECRET_KEY "
                "con una clave segura y distinta al valor por defecto de desarrollo."
            )
        db_url = (cls.SQLALCHEMY_ENGINES or {}).get("default")
        if not db_url:
            raise RuntimeError(
                "En producción es obligatoria la variable de entorno DATABASE_URL."
            )


class TestingConfig(Config):
    """Configuración del entorno de testing."""

    TESTING = True
    CORS_ORIGINS = "*"


# Diccionario de configuraciones
config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}
