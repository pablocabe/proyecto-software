# Registro de eventos y errores

El enunciado pide un registro básico en el backend para depurar: eventos (login, logout) y errores (validaciones, rechazos, excepciones). La salida va a la consola del proceso y a `admin/logs/app.log` (esa carpeta está en `.gitignore`).

No se escribe la contraseña, ni el cuerpo del request, ni los valores de los campos. En el login se anota el email y el motivo (`invalid_credentials`, `user_blocked`, validación).

## Dónde se configura

En `create_app` (`src/web/__init__.py`), antes de registrar blueprints:

1. `configure_logging(app)` — nivel INFO, formato con fecha, nivel y logger, consola y archivo rotativo (`src/web/logging_config.py`).
2. `register_request_logging(app)` — el `after_request` de rechazos, descrito abajo.

En testing no se abre el archivo, para no mezclar pytest con el log de desarrollo. Si `create_app` corre dos veces en el mismo proceso, no se duplican handlers.

## Login y logout

Estos eventos casi nunca son un 4xx. El formulario de la app privada, cuando falla, vuelve a renderizar el login con **200**. El logout redirige con **302**. Por eso están escritos a mano, no dependen del `after_request`.

| Qué | Dónde | Línea de ejemplo |
|---|---|---|
| Login web correcto o rechazado | `src/web/controllers/auth_controller.py` | `Login rechazado: invalid_credentials email=ana@hospital.test` |
| Logout web | el mismo archivo, **antes** de borrar la sesión | `Logout user_id=4` |
| Login y logout de la API | `src/web/api/auth.py` | `Login API correcto user_id=4 email=ana@hospital.test` |

Un login de API que responde 400 o 401 queda además en el `after_request`. La línea de auth dice el motivo; la del `after_request` dice el HTTP. No se pisan.

## Rechazos HTTP: un solo `after_request`

No hace falta un logger en cada `except`.

Los controladores de usuarios, personal, sectores, cupos, pedidos, autorizaciones y entregas atrapan la validación y arman ellos la respuesta (422 del modal, con `success` y `errors`; en la API, 422 `validation_error` cuando el JSON se leyó y no cumple el contrato, 400 `invalid_json` si el cuerpo no se pudo leer, 400 `bad_request` si el filtro es inválido, 409 de conflicto, 403 de permisos). Esa excepción **no llega** a `src/web/handlers/error.py`. Si el log viviera solo ahí, esos rechazos no existirían en el archivo.

`register_request_logging` cuelga un `after_request` en la app. Corre para toda respuesta, cuando el controlador ya terminó, y escribe una línea solo si el status es **4xx o 5xx**:

```text
2026-10-13 11:40:01 WARNING [web.access] respuesta 422 POST /users/new user=web:4
2026-10-13 11:40:08 WARNING [web.access] respuesta 401 POST /api/auth/login user=anonimo
2026-10-13 11:40:15 WARNING [web.access] respuesta 409 POST /api/authorizations/8/reject user=api:2
```

La línea lleva cuatro datos: **status**, **método**, **ruta** y **usuario**.

- App privada: `user=web:<id>` con el `user_id` de la sesión. Sin sesión, `anonimo`.
- API: `user=api:<id>` solo si el Bearer ya dejó el usuario en `g.api_user`. Un token inválido es `anonimo`. No se usa la cookie de la app privada para atribuir una llamada a `/api/*`.
- `/static/` no se anota (un favicon faltante no aporta).

Con eso entran los rechazos de la API y de los modales sin abrir esos archivos. Un alta que el modal rechaza por DNI duplicado o por un campo vacío queda como 422 en esta línea. Un 200 o un 302 (alta correcta, listado, redirect después de un flash) no entra: no es un rechazo.

## Validación que sí llega al manejador central

Algunos errores de dominio y de Pydantic no los atrapa el controlador y caen en `src/web/handlers/error.py`. Además del `after_request`, ese manejador agrega los **nombres** de campo:

```text
WARNING [web.handlers.error] Validación rechazada POST /api/quotas campos=quantity
WARNING [web.access] respuesta 400 POST /api/quotas user=api:2
```

Solo los nombres. `e.errors()` de Pydantic incluye el valor ingresado, y ese valor puede ser una contraseña.

## Excepciones no controladas

`handle_unexpected_exception` registra la traza completa (`logger.exception`) cuando nadie atrapó el error. La respuesta al cliente es un 500 genérico, sin el mensaje interno.

Flask con debug no escribe esa traza por su cuenta (la muestra el debugger y no llama a `log_exception`). Por eso el registro está en nuestro manejador, y en debug o testing se relanza la excepción **después** de loguearla.

Si un controlador hace `except Exception` y devuelve 500 sin relanzar, el `after_request` anota el status y la traza no queda. Ese caso es la excepción a la regla, no el camino normal.

## Qué mirar al depurar

1. `admin/logs/app.log` o la consola de `poetry run flask --app web:create_app run --debug`.
2. Buscar `Login rechazado` o `Login correcto` para la sesión.
3. Buscar `respuesta 4` o `respuesta 5` para un rechazo HTTP, con el usuario que lo provocó.
4. Buscar `Excepción no controlada` para la traza de un 500 que nadie atrapó.
