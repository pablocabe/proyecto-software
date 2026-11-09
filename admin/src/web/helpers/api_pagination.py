"""Paginación uniforme de los listados JSON de ``web/api/``.

Contrato de respuesta:

.. code-block:: json

    {
      "data": [],
      "pagination": {
        "page": 1,
        "per_page": 25,
        "total": 0,
        "total_pages": 1
      }
    }

Si ``total`` es 0, ``total_pages`` es 1 para que la UI no quede en página 0.

Regla de query: entero mal tipeado → ``ValueError`` (el caller responde 400);
``per_page`` por encima del tope de Ajustes → se clippea a ese máximo.
"""

from __future__ import annotations

from flask import jsonify, request

from core.services.system_setting_service import SystemSettingService


def parse_int(value: str | None) -> int | None:
    """Parsea un entero de query; vacío → None; no-entero → ValueError."""
    if value is None:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    return int(raw)


def clip_per_page(raw: int | None) -> int:
    """Acota ``per_page`` al máximo de Ajustes (o ese máximo si viene vacío/fuera de rango)."""
    max_pp = SystemSettingService.get_items_per_page()
    return raw if (raw and 1 <= raw <= max_pp) else max_pp


def parse_page_args() -> tuple[int, int]:
    """Lee ``page`` y ``per_page`` del query string.

    ``page`` ausente o menor a 1 → 1. ``per_page`` ausente o fuera de tope → clip.
    Valor no entero → ValueError (el endpoint responde 400).
    """
    page = max(1, parse_int(request.args.get("page")) or 1)
    return page, clip_per_page(parse_int(request.args.get("per_page")))


def total_pages(total: int, per_page: int) -> int:
    """Cantidad de páginas; mínimo 1 aunque total sea 0."""
    if not per_page:
        return 1
    return max(1, (total + per_page - 1) // per_page) if total else 1


def pagination_dict(total: int, page: int, per_page: int) -> dict:
    """Dict page/per_page/total/total_pages del envelope de listados."""
    return {
        "page": page,
        "per_page": per_page,
        "total": total,
        "total_pages": total_pages(total, per_page),
    }


def paginated_json(items: list, total: int, page: int, per_page: int):
    """Respuesta 200 con ``data`` + ``pagination``."""
    return (
        jsonify(
            {
                "data": items,
                "pagination": pagination_dict(total, page, per_page),
            }
        ),
        200,
    )
