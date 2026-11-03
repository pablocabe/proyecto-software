"""Parsers ligeros de query string para listados (filtros / paginación)."""

from flask import request


def optional_str(name: str) -> str | None:
    value = request.args.get(name, "").strip()
    return value or None


def optional_int(name: str) -> int | None:
    raw = request.args.get(name, "").strip()
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def optional_bool(name: str) -> bool | None:
    raw = request.args.get(name, "").strip().lower()
    if raw in {"1", "true", "si", "sí", "yes"}:
        return True
    if raw in {"0", "false", "no"}:
        return False
    return None
