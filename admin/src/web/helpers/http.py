"""Negociación de contenido de la app privada.

Los modales del listado hacen ``fetch`` al mismo endpoint HTML y piden JSON
con ``Accept: application/json``. Ese JSON es interno de la interfaz de
administración (errores del formulario, sesión y permisos). No forma parte
de la API (``web/api/``), que se autentica con JWT y usa otro sobre.

``wants_json`` es el único lugar que decide el formato de la respuesta.
Controladores y gates (``login_required``, ``permission_required``) lo usan
para elegir ``jsonify`` o ``render_template`` / ``redirect``. Las dos ramas
comparten la misma validación y el mismo servicio.

No mira ``X-Requested-With`` ni ``request.is_json``. El segundo es el
``Content-Type`` del cuerpo: un modal manda ``FormData``, no JSON.
"""

from flask import request


def wants_json() -> bool:
    """True si el cliente prefiere ``application/json`` por encima de HTML.

    Un navegador que abre la página manda ``text/html`` (y a veces ``*/*``).
    Eso no cuenta como JSON: si las calidades empatan, gana HTML, que es el
    formato de la app privada. El ``fetch`` del modal manda solo
    ``Accept: application/json``, y en ese caso esta función devuelve True.
    """
    if not request.headers.get("Accept"):
        return False
    accept = request.accept_mimetypes
    best = accept.best_match(["application/json", "text/html"])
    if best != "application/json":
        return False
    return accept["application/json"] > accept["text/html"]
