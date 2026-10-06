"""Ejemplo de controlador alineado a RULES.md.

Patrón a copiar:
  Controlador (HTTP) → DTO Pydantic → Servicio de negocio → Repositorio

No hay example_services.py a propósito: el servicio real es UserService
(en core/services/). Un "ExampleUserService" duplicaría reglas y volvería
al anti-patrón (dict crudo, español en core, User(**data)).

Cuando exista el CRUD completo, este blueprint se reemplaza por users_controller.
"""

from flask import Blueprint, flash, redirect, render_template, request, url_for
from pydantic import ValidationError

from core.services.role_service import RoleService
from core.services.sector_service import SectorService
from core.services.user_service import UserService, UserValidationError
from core.validators.user_validators import UserCreateDTO

from ..helpers.form_errors import codigos_en_espanol, mensajes_en_espanol

# Blueprint = controlador del módulo (capa web)
example_bp = Blueprint("example_user", __name__, url_prefix="/example-users")


def _form_context(form=None, errores=None):
    """Datos que necesita el template: form, errores y selects (vía servicios)."""
    return {
        "form": form or {},
        "errores": errores or {},
        # Catálogos: el controlador pide a los servicios, no a los repos
        "roles": RoleService.list_all(),
        "sectors": SectorService.list_active(),
    }


@example_bp.route("/create", methods=["GET", "POST"])
def create():
    """
    Capa de Controlador (solo HTTP):
    - Lee el formulario
    - Arma el DTO (capa 1, sin BD)
    - Delega la lógica de negocio en UserService
    - Traduce errores a español y elige template / redirect
    No toca db.session ni hashea contraseñas acá.
    """
    if request.method == "POST":
        # 1. Texto del formulario → dict (todo llega como string)
        form_data = request.form.to_dict()

        # 2. Capa 1: forma del envío (tipos, largos, email, passwords). Sin BD.
        try:
            data = UserCreateDTO(**form_data)
        except ValidationError as error:
            # Pydantic falló: traducir type → frase ES y volver a dibujar el form
            return render_template(
                "example_users/create.html",
                **_form_context(form=form_data, errores=mensajes_en_espanol(error)),
            )

        # 3. Capa 2 + persistencia: unicidad, rol/sector, hash, save (todo en el servicio)
        try:
            UserService.create(data)
        except UserValidationError as error:
            # El servicio devolvió códigos EN (email_taken, etc.): traducir en web
            return render_template(
                "example_users/create.html",
                **_form_context(
                    form=form_data,
                    errores=codigos_en_espanol(error.errors),
                ),
            )

        # 4. Éxito: PRG (Post-Redirect-Get) + mensaje flash en español
        flash("Usuario creado con éxito.", "success")
        return redirect(url_for("example_user.create"))

    # GET: formulario vacío + listas para los <select>
    return render_template("example_users/create.html", **_form_context())
