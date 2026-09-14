from dataclasses import dataclass
from flask import render_template


@dataclass
class ErrorHandler:
    code: int
    message: str
    description: str


def bad_request(e):
    error = ErrorHandler(
        code=400,
        message="Solicitud incorrecta",
        description="El servidor no pudo procesar la solicitud debido a una sintaxis inválida o datos erróneos.",
    )
    return render_template("error.html", error=error), 400

# va a ser utiles mas tarde para manejar errores de autenticacion y autorizacion
def unauthorized(e):
    error = ErrorHandler(
        code=401,
        message="No autorizado",
        description="Debes iniciar sesión para acceder a este recurso.",
    )
    return render_template("error.html", error=error), 401


def forbidden(e):
    error = ErrorHandler(
        code=403,
        message="Acceso denegado",
        description="No tienes los permisos necesarios para acceder a este recurso.",
    )
    return render_template("error.html", error=error), 403


def not_found(e):
    error = ErrorHandler(
        code=404,
        message="Página no encontrada",
        description="El recurso solicitado no existe o no se encuentra disponible.",
    )
    return render_template("error.html", error=error), 404


def internal_server_error(e):
    error = ErrorHandler(
        code=500,
        message="Error interno del servidor",
        description="Ocurrió una condición inesperada en el servidor que impidió completar la solicitud.",
    )
    return render_template("error.html", error=error), 500