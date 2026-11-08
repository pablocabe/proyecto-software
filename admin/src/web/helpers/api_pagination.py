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
"""

from __future__ import annotations

from flask import jsonify, request

from core.services.system_setting_service import SystemSettingService


def clip_per_page(raw: int | None) -> int:
    """Acota ``per_page`` al máximo de Ajustes (o ese máximo si viene vacío/inválido)."""
    max_pp = SystemSettingService.get_items_per_page()
    return raw if (raw and 1 <= raw <= max_pp) else max_pp


def parse_page_args() -> tuple[int, int]:
    """Lee ``page`` y ``per_page`` del query string (estilo Flask ``type=int``)."""
    page = max(1, request.args.get("page", default=1, type=int) or 1)
    return page, clip_per_page(request.args.get("per_page", type=int))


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
