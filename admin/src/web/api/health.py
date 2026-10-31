"""Health check de la API.

El enunciado (modo kiosco) pide informar en pantalla si se pierde la conexión
con la API, y da como ejemplo un health check. El portal puede consultarlo
periódicamente: si no hay respuesta, la API no está alcanzable.

#### ``GET /api/health``

- **Rol(es):** ninguno. No pide token ni permiso.
- **Entrada:** ninguna.
- **Salida:** ``{"status": "ok"}`` con HTTP 200 si el proceso Flask responde.
- **Reglas de negocio:** no toca la base ni datos de negocio. Solo confirma
  que el servidor está arriba. Sigue respondiendo durante el mantenimiento
  (como ``GET /api/configuration``): el 503 del resto de ``/api`` no aplica
  acá, para no confundir “sitio en mantenimiento” con “API caída”.
- **Errores:** si el proceso no responde, el cliente no recibe HTTP (timeout
  o error de red). Esa ausencia de respuesta es la señal para el kiosco.
"""

from flask import Blueprint, jsonify

health_api_bp = Blueprint("api_health", __name__, url_prefix="/api")


@health_api_bp.get("/health")
def get_health():
    """Confirma que la API está alcanzable. Sin autenticación."""
    return jsonify({"status": "ok"}), 200
