"""Pruebas del principio Fail-Fast en la configuración de producción (§devolución docente)."""

import os
import pytest
from web import create_app
from web.config import ProductionConfig


def test_development_config_loads_with_local_defaults(monkeypatch):
    """El entorno de desarrollo debe levantar sin exigir variables de producción."""
    from core import database
    monkeypatch.setattr(database, "create_tables", lambda: None)
    app = create_app("development")
    assert app.config["SECRET_KEY"] == "dev-only-change-me-hospital-ludovica-32b"
    assert app.config["TESTING"] is False
    assert app.config["SQLALCHEMY_ENGINES"]["default"].startswith("postgresql+psycopg://")


def test_production_fails_if_secret_key_is_dev_default(monkeypatch):
    """En producción no se permite usar la clave secreta por defecto de desarrollo."""
    monkeypatch.setenv("SECRET_KEY", "dev-only-change-me-hospital-ludovica-32b")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@host:5432/db")
    # Actualizamos atributos de clase evaluados
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", "dev-only-change-me-hospital-ludovica-32b")
    monkeypatch.setattr(
        ProductionConfig,
        "SQLALCHEMY_ENGINES",
        {"default": "postgresql+psycopg://user:pass@host:5432/db"},
    )

    with pytest.raises(RuntimeError) as exc_info:
        create_app("production")
    assert "SECRET_KEY" in str(exc_info.value)


def test_production_fails_if_secret_key_missing(monkeypatch):
    """En producción no se permite levantar sin SECRET_KEY."""
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:pass@host:5432/db")
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", None)
    monkeypatch.setattr(
        ProductionConfig,
        "SQLALCHEMY_ENGINES",
        {"default": "postgresql+psycopg://user:pass@host:5432/db"},
    )

    with pytest.raises(RuntimeError) as exc_info:
        create_app("production")
    assert "SECRET_KEY" in str(exc_info.value)


def test_production_fails_if_database_url_missing(monkeypatch):
    """En producción no se permite levantar sin DATABASE_URL."""
    valid_secret = "una-clave-real-muy-segura-y-larga-para-produccion-123456"
    monkeypatch.setenv("SECRET_KEY", valid_secret)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", valid_secret)
    monkeypatch.setattr(ProductionConfig, "SQLALCHEMY_ENGINES", {"default": None})

    with pytest.raises(RuntimeError) as exc_info:
        create_app("production")
    assert "DATABASE_URL" in str(exc_info.value)


def test_production_succeeds_with_valid_config(monkeypatch):
    """En producción levanta correctamente si SECRET_KEY y DATABASE_URL son válidas."""
    valid_secret = "clave-super-secreta-produccion-hospital-32b-minimo"
    valid_db = "postgresql+psycopg://user:pass@remote:5432/ludovica_prod"
    monkeypatch.setenv("SECRET_KEY", valid_secret)
    monkeypatch.setenv("DATABASE_URL", valid_db)
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", valid_secret)
    monkeypatch.setattr(ProductionConfig, "SQLALCHEMY_ENGINES", {"default": valid_db})

    from core import database
    monkeypatch.setattr(database, "create_tables", lambda: None)

    app = create_app("production")
    assert app.config["SECRET_KEY"] == valid_secret
    assert app.config["SQLALCHEMY_ENGINES"]["default"] == valid_db


def test_production_succeeds_with_vault_config_system_secret_key(monkeypatch):
    """En producción acepta CONFIG_SYSTEM_SECRET_KEY inyectada por Vault."""
    valid_secret = "clave-inyectada-desde-vault-config-system-secret-key-32b"
    valid_db = "postgresql+psycopg://user:pass@remote:5432/ludovica_prod"
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("CONFIG_SYSTEM_SECRET_KEY", valid_secret)
    monkeypatch.setenv("DATABASE_URL", valid_db)
    monkeypatch.setattr(ProductionConfig, "SECRET_KEY", valid_secret)
    monkeypatch.setattr(ProductionConfig, "SQLALCHEMY_ENGINES", {"default": valid_db})

    from core import database
    monkeypatch.setattr(database, "create_tables", lambda: None)

    app = create_app("production")
    assert app.config["SECRET_KEY"] == valid_secret


