"""Traducción de errores de validación a frases en español (capa web)."""

from pydantic import ValidationError

_POR_CAMPO = {
    ("email", "email_format"): "Ingresá un email válido.",
    ("email", "email_taken"): "Ese email ya está registrado.",
    ("email", "missing"): "El email es obligatorio.",
    ("email", "string_too_short"): "El email es obligatorio.",
    ("dni", "dni_digits"): "El DNI debe tener entre 7 y 8 dígitos.",
    ("dni", "dni_taken"): "Ese DNI ya está registrado.",
    (
        "dni",
        "jefe_other_sector",
    ): "No podés agregar a esta persona porque es jefe de otro sector.",
    ("dni", "jefe_same_sector"): "Esta persona ya es jefe de este sector.",
    ("password", "string_too_short"): "La contraseña debe tener al menos 8 caracteres.",
    ("password", "password_too_long"): "La contraseña es demasiado larga.",
    ("password", "missing"): "La contraseña es obligatoria.",
    ("password", "password_required"): "La contraseña es obligatoria.",
    (
        "confirm_password",
        "string_too_short",
    ): "La contraseña debe tener al menos 8 caracteres.",
    ("confirm_password", "password_too_long"): "La contraseña es demasiado larga.",
    ("confirm_password", "passwords_mismatch"): "Las contraseñas no coinciden.",
    ("amount", "missing"): "La cantidad es obligatoria.",
    ("amount", "int_parsing"): "Ingresá un número entero.",
    ("amount", "greater_than"): "La cantidad tiene que ser mayor que {gt}.",
    ("amount", "less_than_equal"): "La cantidad no puede superar {le}.",
    ("role_id", "missing"): "El rol es obligatorio.",
    ("role_id", "int_parsing"): "El rol es inválido.",
    ("role_id", "greater_than"): "El rol es inválido.",
    ("role_id", "role_not_found"): "El rol no existe.",
    ("sector_id", "int_parsing"): "El sector es inválido.",
    ("sector_id", "greater_than"): "El sector es inválido.",
    (
        "sector_id",
        "sector_required",
    ): "El sector es obligatorio para este tipo de asignación.",
    ("sector_id", "sector_not_found"): "El sector no existe.",
    ("sector_id", "sector_inactive"): "No se puede asociar un sector inactivo.",
    (
        "sector_id",
        "chief_not_jefe",
    ): "Solo se pueden asignar usuarios con rol Jefe de Servicio.",
    ("sector_id", "chief_inactive"): "No se puede asignar un jefe bloqueado.",
    ("sector_id", "chief_other_sector"): "Ese jefe ya está asignado a otro sector.",
    ("personnel_type_id", "missing"): "El tipo de personal es obligatorio.",
    ("personnel_type_id", "int_parsing"): "El tipo de personal es inválido.",
    ("personnel_type_id", "personnel_type_not_found"): "El tipo de personal no existe.",
    ("menu_type_id", "missing"): "El tipo de menú es obligatorio.",
    ("menu_type_id", "int_parsing"): "El tipo de menú es inválido.",
    ("menu_type_id", "menu_type_not_found"): "El tipo de menú no existe.",
    ("form", "admin_not_destroyable"): "No se puede desactivar un administrador.",
    ("is_active", "admin_not_blockable"): "No se puede desactivar un administrador.",
    (
        "items_per_page",
        "missing",
    ): "La cantidad de elementos por página es obligatoria.",
    ("items_per_page", "int_parsing"): "Ingresá un número entero.",
    (
        "items_per_page",
        "greater_than_equal",
    ): "La cantidad tiene que ser al menos {ge}.",
    ("items_per_page", "less_than_equal"): "La cantidad no puede superar {le}.",
    (
        "maintenance_message",
        "string_too_long",
    ): "El mensaje no puede superar los {max_length} caracteres.",
    ("name", "name_taken"): "Ya existe un sector con ese nombre.",
    ("name", "name_format"): "El nombre tiene caracteres no permitidos.",
    ("name", "missing"): "El nombre es obligatorio.",
    ("description", "missing"): "La descripción es obligatoria.",
    (
        "description",
        "string_too_long",
    ): "La descripción no puede superar los {max_length} caracteres.",
    (
        "is_active",
        "sector_has_active_users",
    ): "No se puede desactivar un sector con usuarios activos.",
    ("chief_ids", "chief_not_found"): "Uno de los jefes seleccionados no existe.",
    (
        "chief_ids",
        "chief_not_jefe",
    ): "Solo se pueden asignar usuarios con rol Jefe de Servicio.",
    ("chief_ids", "chief_inactive"): "No se puede asignar un jefe bloqueado.",
    ("chief_ids", "chief_other_sector"): "Ese jefe ya está asignado a otro sector.",
    (
        "chief_ids",
        "chiefs_require_active_sector",
    ): "No se pueden asignar jefes a un sector inactivo.",
    ("form", "csv_empty"): "El archivo CSV está vacío.",
    ("form", "csv_no_rows"): "El archivo CSV no tiene filas de datos.",
    (
        "form",
        "csv_columns",
    ): "Faltan columnas obligatorias en el CSV: {columns}.",
    (
        "personnel_type_id",
        "greater_than",
    ): "El tipo de personal no existe o es inválido.",
    (
        "menu_type_id",
        "greater_than",
    ): "El tipo de menú no existe o es inválido.",
    ("first_name", "missing"): "El nombre es obligatorio.",
    ("first_name", "string_too_short"): "El nombre es obligatorio.",
    ("first_name", "name_format"): "El nombre tiene caracteres no permitidos.",
    ("last_name", "missing"): "El apellido es obligatorio.",
    ("last_name", "string_too_short"): "El apellido es obligatorio.",
    ("last_name", "name_format"): "El apellido tiene caracteres no permitidos.",
}

_POR_TIPO = {
    "missing": "Este campo es obligatorio.",
    "string_too_short": "Este campo es obligatorio.",
    "string_too_long": "Este campo no puede superar los {max_length} caracteres.",
    "int_parsing": "Ingresá un número entero.",
    "time_format": "Ingresá una hora válida (hh:mm).",
    "time_type": "Ingresá una hora válida (hh:mm).",
    "meal_window": "El fin tiene que ser posterior al inicio.",
    "greater_than": "El valor tiene que ser mayor que {gt}.",
    "greater_than_equal": "El valor tiene que ser al menos {ge}.",
    "less_than_equal": "El valor no puede superar {le}.",
    "name_format": "Usá solo letras, espacios, guion o apóstrofe.",
}


def _frase_de_item(campo: str, tipo: str, ctx: dict | None = None) -> str:
    """Arma la frase en español de un error (campo + tipo Pydantic/código)."""
    ctx = ctx or {}
    plantilla = _POR_CAMPO.get((campo, tipo)) or _POR_TIPO.get(tipo)
    if plantilla is None:
        return "Revisá este campo."
    try:
        return plantilla.format(**ctx)
    except (KeyError, ValueError):
        return plantilla


def mensajes_en_espanol(error: ValidationError) -> dict[str, str]:
    """Arma la frase de cada campo a partir del type que mandó Pydantic."""
    salida: dict[str, str] = {}
    # include_input=False evita filtrar valores (p. ej. contraseña). Se conserva
    # ctx para armar mensajes con {ge}/{le}/{max_length}.
    for item in error.errors(include_input=False):
        campo = str(item["loc"][0]) if item["loc"] else "form"
        if campo in salida:
            continue
        salida[campo] = _frase_de_item(campo, item["type"], item.get("ctx") or {})
    return salida


def items_en_espanol(items: list[dict]) -> dict[str, str]:
    """Igual que mensajes_en_espanol, pero desde la lista de error.errors()."""
    salida: dict[str, str] = {}
    for item in items:
        loc = item.get("loc") or ()
        campo = str(loc[0]) if loc else "form"
        if campo in salida:
            continue
        salida[campo] = _frase_de_item(campo, item.get("type") or "", item.get("ctx") or {})
    return salida


def codigos_en_espanol(errors: dict[str, str], *, ctx: dict | None = None) -> dict[str, str]:
    """Traduce campo -> código (capa 2 del servicio) a frases en español."""
    ctx = ctx or {}
    return {campo: _frase_de_item(campo, codigo, ctx) for campo, codigo in errors.items()}
