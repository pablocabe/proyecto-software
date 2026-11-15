"""Parsers ligeros de query string para listados (filtros / paginación)."""

from flask import request


def optional_str(name: str) -> str | None:
    """Lee un query string; vacío → None."""
    value = request.args.get(name, "").strip()
    return value or None


def optional_int(name: str) -> int | None:
    """Lee un entero de query; vacío → None; no-entero → ValueError."""
    raw = request.args.get(name, "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"Parámetro '{name}' inválido.") from exc


def optional_bool(name: str) -> bool | None:
    """Lee un bool de query (1/true/si/sí/yes o 0/false/no); resto → None."""
    raw = request.args.get(name, "").strip().lower()
    if raw in {"1", "true", "si", "sí", "yes"}:
        return True
    if raw in {"0", "false", "no"}:
        return False
    return None
