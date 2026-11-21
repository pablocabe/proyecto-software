# Ampliaciones de la API — Etapa 2

Contrato de los endpoints **nuevos** y de los **cambios** sobre la Etapa 1 que usa el portal, más `GET /api/health` del modo kiosco.

Describe **lo implementado** en `admin/`: entrada, salida, reglas y errores reales. Formato por ficha: **Tipo**, **Rol(es) / permiso**, **Entrada**, **Salida**, **Reglas de negocio**, **Errores**, y **Cambio** cuando altera un contrato existente. Rutas de implementación relativas a `admin/src/`.

Sobre de error uniforme:

```json
{ "error": { "code": "...", "message": "...", "fields": { } } }
```

`fields` es opcional (fechas, personas u otros datos del conflicto/validación). Lo arman endpoints, JWT (`web/helpers/jwt_auth.py`), handlers (`web/handlers/error.py`) y el 503 de mantenimiento (`web/__init__.py`) vía el helper único `web.helpers.api_errors.api_error`. El modal Jinja de la app privada sigue con `success`/`errors`.

Convención de códigos:

- **400** — JSON ilegible/ausente (`invalid_json`), JSON que no es un objeto `{...}` (`bad_request`), query inválida, o regla de “pedido mal formado” (corte, fechas, etc.).
- **422** — ya hay un objeto JSON pero no cumple el schema/DTO (Pydantic).
- **401** — token ausente, inválido o revocado.
- **403** — autenticado sin permiso o fuera de alcance / rol.
- **409** — conflicto de estado o de unicidad.
- **503** — mantenimiento (`code`: `maintenance`), salvo `GET /api/configuration` y `GET /api/health`.

---

## Índice

1. [Autenticación](#autenticación) — `POST /api/auth/google`
2. [Sectores y datos generales](#sectores-y-datos-generales) — `configuration`, `health`
3. [Modo mantenimiento](#modo-mantenimiento-api) — qué responde 503 y qué no
4. [Personal](#personal) — sector actual, sin `fecha`
5. [Pedidos de comidas](#pedidos-de-comidas) — un pedido/día, PUT un día, periodicidad↔rango, cupo, corte, Regular/Excepción, 409 si la comida ya está en otro pedido
6. [Autorización de pedidos](#autorización-de-pedidos) — corrección, `updated_at`, reject, fechas, resident-lunches
7. [Cupos por sector](#cupos-por-sector)
8. [Entregas](#entregas)
9. [Resúmenes](#resúmenes) — `overview` y reportes consolidados (pedidos / autorizaciones / entregas)
10. [Exportaciones](#exportaciones) — `formato=csv` (authorized-meals + summaries)
11. [Criterios transversales](#criterios-transversales-sin-cambio-de-forma)
12. [Índice rápido](#índice-rápido)

---

## Autenticación

### `POST /api/auth/google` — iniciar sesión con una cuenta de Google

- **Tipo:** endpoint nuevo (Etapa 2).
- **Rol(es) / permiso:** no requiere autenticación previa (igual que `POST /api/auth/login`). Lo usan Jefe de Servicio, Servicio de Alimentación y Sector Comedor.
- **Entrada (JSON):** `id_token` (obligatorio) o alias `credential` (mismo valor; GIS a veces manda ese nombre):

```json
{ "id_token": "<ID token de Google Identity Services>" }
```

- **Salida (200):** la misma forma que el login con email/contraseña:

```json
{
  "access_token": "<JWT propio>",
  "token_type": "Bearer",
  "user": {
    "id": 1,
    "first_name": "...",
    "last_name": "...",
    "email": "...",
    "role": "Jefe de Servicio",
    "sector": { "id": 4, "name": "Pediatría" }
  }
}
```

`sector` es `null` si el usuario no tiene sector. No hay `sector_id` suelto (`user_public_dict`).

- **Reglas de negocio:**
  - Verificar firma del ID token, emisor (Google), audiencia = Client ID configurado (`GOOGLE_CLIENT_ID`) y vencimiento.
  - Buscar al usuario por el **email verificado** de la cuenta de Google.
  - Permitir el ingreso solo a usuarios **activos** con rol Jefe de Servicio, Servicio de Alimentación o Sector Comedor.
  - **No** crear usuarios automáticamente: el alta sigue a cargo del Administrador en la app privada.
  - Emitir el mismo JWT Bearer que `POST /api/auth/login` (implementación propia; no se confía en un email enviado por el cliente).
- **Errores:**
  - **400** (`invalid_json`) si el cuerpo está ausente, es ilegible o es `null`.
  - **400** (`bad_request`) si el JSON no es un objeto `{...}` (p. ej. array o string).
  - **422** (`validation_error`) si el objeto no trae `id_token`/`credential` válidos (DTO / Pydantic).
  - **401** (`invalid_google_token`) si el ID token es inválido, expiró, el emisor o la audiencia no coinciden, o el email no está verificado.
  - **403** si el email no corresponde a un usuario activo con rol habilitado para el portal (incluye Administrador: debe entrar por la app privada; códigos `user_not_registered` / `user_blocked` / `forbidden`).
  - **503** (`maintenance`) si el sitio está en modo mantenimiento (igual que `POST /api/auth/login`: no se emite token nuevo).
- **Implementación:** `web/api/auth.py` → `login_google` (`read_json_object` + `GoogleLoginDTO`); verificación en `core/utils/google_auth.py` / `AuthService.authenticate_google`.

---

## Sectores y datos generales

### `GET /api/configuration` — parámetros generales para las interfaces

- **Cambio sobre la Etapa 1:** completa la salida (antes pendiente) y **deja de requerir autenticación**, para poder mostrar mantenimiento antes del login.
- **Rol(es) / permiso:** cualquiera, autenticado o no. Sin permiso de catálogo. (`setting_show` sigue siendo solo la pantalla Ajustes de la app privada.)
- **Entrada:** ninguna.
- **Salida (200):**

```json
{
  "items_per_page": 25,
  "is_maintenance": false,
  "maintenance_message": "El sitio se encuentra en mantenimiento.",
  "order_cutoff": "18:00",
  "meal_hours": [
    { "id": 1, "name": "Desayuno", "start": "06:00", "end": "09:00" },
    { "id": 2, "name": "Almuerzo", "start": "11:00", "end": "14:00" },
    { "id": 3, "name": "Merienda", "start": "15:00", "end": "17:00" },
    { "id": 4, "name": "Cena", "start": "19:00", "end": "22:00" }
  ]
}
```

Horarios en `HH:MM`. El `id` es el del tipo de comida de esa ventana (1 a 4 con el seed). El `name` sale del catálogo; si falta la fila, queda el nombre por defecto de la ventana.

- **Reglas de negocio:**
  - Los valores los administra el Administrador en Ajustes.
  - No devuelve datos sensibles.
  - Incluye `is_maintenance` y `maintenance_message` para que el portal muestre la pantalla de mantenimiento **antes del login** (ver [Modo mantenimiento](#modo-mantenimiento-api)).
  - Si `maintenance_message` está vacío en BD, esta ruta y el 503 usan el mismo texto por defecto («El sitio se encuentra en mantenimiento.»).
  - `order_cutoff` es la hora límite del **día anterior** a la fecha del pedido (hora de pared Argentina en el servidor).
- **Errores:**
  - **404** si no hay fila de ajustes en el sistema.
- **Implementación:** `web/api/catalog.py` → `get_configuration`; payload en `SystemSettingService.configuration_payload`.

### `GET /api/health` — comprobar que la API está alcanzable

- **Tipo:** endpoint nuevo (Etapa 2; modo kiosco del enunciado). No figura en la lista de *Ampliaciones*, pero el kiosco lo necesita para distinguir “API caída” de “mantenimiento”.
- **Rol(es) / permiso:** ninguno. No pide token ni permiso.
- **Entrada:** ninguna.
- **Salida (200):** `{ "status": "ok" }`.
- **Reglas de negocio:**
  - No toca la base ni datos de negocio.
  - Sigue respondiendo durante el mantenimiento (igual que `configuration`): el 503 del resto de `/api` no debe confundirse con “API caída”.
- **Errores:** si el proceso no responde, el cliente no recibe HTTP (timeout / error de red). Esa ausencia es la señal para el kiosco.
- **Implementación:** `web/api/health.py`.

---

## Modo mantenimiento (API)

Contrato del gate `enforce_maintenance` en `web/__init__.py` (Etapa 2).

Mientras `is_maintenance` sea verdadero en Ajustes:

| Responde **200** | Responde **503** (`code`: `maintenance`) |
| --- | --- |
| `GET /api/configuration` | Resto de `/api/*`, **incluidos** `POST /api/auth/login`, `POST /api/auth/google`, `POST /api/auth/logout` y `GET /api/auth/me` |
| `GET /api/health` | |

Cuerpo típico del 503:

```json
{ "error": { "code": "maintenance", "message": "El sitio se encuentra en mantenimiento." } }
```

`message` es el configurado en Ajustes, o el default si está vacío (el mismo que expone `maintenance_message` en `GET /api/configuration`).

**También fuera del 503 (no son rutas de negocio del portal):**

- `OPTIONS` (preflight CORS): si recibiera 503, el browser reportaría error CORS en lugar del mantenimiento.
- Sesión **Flask** de la app privada con permiso `setting_update`: bypass total (HTML y `/api`) para poder apagar el modo en Ajustes. El portal no manda esa cookie.
- Login/logout **Flask** (`auth.login` / `auth.logout`) de la app privada.

**JWT no exime del 503.** Un Bearer vigente no evita el bloqueo; el portal retiene el token en el cliente y, al salir del modo, vuelve a operar con `GET /api/auth/me` si el token sigue válido.

**Implementación:** `web/__init__.py` → `enforce_maintenance`; mensaje vía `SystemSettingService.get_maintenance_message` / `configuration_payload`.

---

## Personal

### `GET /api/personnel`, `GET /api/personnel/{person_id}` y `GET /api/sectors/{sector_id}/personnel` — sector actual

- **Aclaración sobre la Etapa 1:** el personal **no** tiene asignaciones con fecha. Donde la Etapa 1 hablaba de “asignación vigente”, debe entenderse:
  - Personal Fijo cuyo **sector actual** es el del Jefe, o
  - persona de tipo **Residente**.
- **Cambio sobre la Etapa 1:** se elimina el query opcional `fecha` de `GET /api/sectors/{sector_id}/personnel`. Siempre lista el personal **activo** cuyo sector actual es el indicado.
- **Rol(es) / permiso:** `personnel_show` (Jefe, Alimentación, Comedor). Alcance: el Jefe solo opera su sector (y puede buscar residentes en `GET /api/personnel`).
- **Entrada:** sin cambios relevantes salvo la baja de `fecha` en el personal del sector; el resto de filtros y paginación se mantienen.
- **Salida:** sin cambio de forma respecto de la Etapa 1.
- **Reglas de negocio:** el Jefe solo ve su sector. Otro `sector_id` responde **403** aunque ese id no exista. Alimentación y Comedor reciben **404** si el sector no existe.
- **Errores:** los de la Etapa 1; ya no aplica validación por fecha de asignación.
- **Implementación:** `web/api/personnel.py` → `list_sector_personnel` (no lee `fecha`).

---

## Pedidos de comidas

### `POST /api/requests` y `PUT /api/requests/{request_id}` — misma comida ya asignada

- **Cambio sobre la Etapa 1:** además de no repetir persona + fecha + tipo de comida dentro del pedido, **no** se registra la solicitud si esa persona ya tiene la misma comida el mismo día en **otro pedido** (otro sector, o el sector Residentes). El enunciado lo pide para Residente; el servidor lo aplica a cualquier persona del payload.
- **Rol(es) / permiso:** Jefe de Servicio (`order_new` / `order_update`), limitado a su sector.
- **Errores adicionales:**
  - **409** (`conflict`) con mensaje que nombra persona, fecha, comida y sector; `fields` incluye `person_id`, `person_name`, `date`, `meal_type_id`, `meal_type`, `sector_id`, `sector_name`, `request_id`.

### `POST /api/requests` — un pedido por sector y fecha

- **Aclaración / cambio:** cada sector tiene **un** pedido por fecha, que agrupa las cuatro comidas. Una carga semanal o mensual crea **un `Order` por cada día** del período (ya no un solo pedido con viandas de varios días).
- **Rol(es) / permiso:** Jefe de Servicio (`order_new`).
- **Entrada (JSON):**

| Campo | Obligatorio | Descripción |
| --- | --- | --- |
| `periodicity` | sí | `diaria`, `semanal` o `mensual` |
| `date` / `fecha` / `load_date` **o** `start_date`/`end_date` | sí | El cliente define el período; la API no inventa semana ni mes |
| `excluded_dates` | no | Lista `YYYY-MM-DD` a saltear (semanal/mensual). Se resta **antes** del corte y del 409 |
| `meal_data` o `requests` | sí | `meal_data`: mapa `meal_type_id` → lista ordenada de `person_id`. `requests`: lista de `{ person_id, meal_type_id, meal_date? }` |

El sector **no** viaja en el body: se toma del usuario autenticado. IDs repetidos en la misma comida se descartan; no son un error.

- **Salida (201):**

```json
{
  "message": "...",
  "id": 10,
  "ids": [10, 11, 12],
  "orders": [
    { "id": 10, "date": "2026-11-13", "status": "Confirmado", "updated_at": "..." }
  ],
  "status": "Confirmado",
  "updated_at": "..."
}
```

`id` / header `Location` apuntan al primer día creado.

- **Reglas de negocio:**
  - El rango debe encajar con `periodicity` (**422** si no): `diaria` = un solo día; `semanal` ≤ 7 días corridos; `mensual` = mismo mes calendario.
  - Si **alguno** de los días que sí se cargan ya tiene pedido para el sector, **no se escribe ninguno** y responde 409. El conflicto no mira el estado: un pedido Rechazado también ocupa esa fecha.
  - Para agregar comidas o personas a un día que ya tiene pedido: `PUT /api/requests/{request_id}` (solo estado Confirmado; ver abajo: un solo día).
  - Dentro del día no se repite persona + tipo de comida (los ids repetidos se descartan).
  - Si el sector **no tiene cupo** configurado para alguna comida del pedido → **400** (hay que crear el cupo antes).
  - Una fecha de `excluded_dates` fuera del período se ignora.
  - Si `excluded_dates` no es una lista, o una fecha tiene formato inválido → **422** (DTO / Pydantic).
  - Si tras excluir no queda ningún día → **400**.
  - El 400 de la Etapa 1 por “persona sin asignación vigente” pasa a **400** si la persona no existe, está inactiva, es Personal Fijo de otro sector o no tiene tipo de menú.
- **Errores:**
  - **400** (`invalid_json` / `bad_request`) si el cuerpo no es un objeto JSON válido (vía `read_json_object`).
  - **400** si faltan fecha/rango usable, no hay personas/`meal_data`, no hay cupo, o regla de negocio de “pedido mal formado”.
  - **409** si alguna fecha ya tiene pedido: `fields.dates` = lista de `{ "date", "request_id" }` (para que el portal ofrezca editar).
  - **422** si el objeto no cumple el DTO (`periodicity`, rango vs periodicidad, formato de fechas, `excluded_dates`, etc.).
  - **403** si el usuario no tiene sector. En este `POST` el sector sale del token: no hay forma de pedir otro.
- **Implementación:** `web/api/request_controller.py`; orquestación en `OrderService.create_orders_for_period`.

### `PUT /api/requests/{request_id}` — un solo día

- **Regla:** el `PUT` modifica **un** pedido = **una** fecha. La carga multi-día es solo vía `POST` (un `Order` por día).
  - Si `periodicity` es `diaria` y el body manda un rango → **422** (DTO: rango vs periodicidad).
  - Si el DTO acepta el rango (`semanal`/`mensual`) pero `start_date` ≠ `end_date` → **400** (el controller exige un solo día).
  - Si no vienen fechas, se usa el `load_date` del pedido.
  - Mover la fecha a un día que ya tiene otro pedido del sector → **409** con `fields.dates` (`date`, `request_id`).
- **Estado:** solo pedidos en estado Confirmado (si no → **409**). El `DELETE` es igual: otro estado → **409**; otro sector → **403**; inexistente → **404**; si sale bien, **204** sin cuerpo. El `PUT` de otro sector es **403** y el de un id inexistente es **404**.
- **Corte:** mira el día que el pedido ya tiene y el día nuevo (si se mueve la fecha).
- **Salida (200):** `message`, `id`, `status`, `updated_at`.

### `POST`, `PUT` y `DELETE /api/requests` — horario de corte y fechas pasadas

- **Cambio:** no se crean pedidos para fechas pasadas ni para fechas cuyo corte ya pasó; tampoco se modifican ni eliminan una vez pasado el corte.
- **Reglas de negocio:**
  - El corte lo define Ajustes y se informa en `GET /api/configuration` (`order_cutoff`).
  - Ejemplo: corte 18:00 → el pedido del jueves se puede cargar/editar/borrar hasta el **miércoles a las 18:00:00** inclusive; el instante siguiente cierra. El pedido de hoy ya está cerrado, porque su corte fue ayer. Comparación en `America/Argentina/Buenos_Aires` en el servidor (`OrderService.closed_dates`).
  - En lotes semanales/mensuales, si **alguno** de los días a cargar ya venció, no se registra ningún día.
  - Los días de `excluded_dates` no entran en esa validación.
  - El `PUT` mira el día actual del pedido y el día nuevo (si se mueve).
- **Errores adicionales:**
  - **400** (`bad_request`, `OrderCutoffError`) con `fields.dates` = lista de `YYYY-MM-DD` cerradas.

### `POST` y `PUT /api/requests` — Regular / Excepción

- **Aclaración:** por fecha y tipo de comida, las solicitudes son **Regulares** en el orden de incorporación hasta completar el cupo del sector; el resto, **Excepción**.
- **Reglas de negocio:**
  - Al modificar, las que se mantienen conservan su orden; las nuevas van al final.
  - Si se quita una Regular, la primera Excepción de esa comida pasa a Regular.
  - Un cambio de cupo posterior **no** reescribe pedidos ya guardados.
- **Implementación:** `OrderService.create_orders_for_period`, `_save_order_requests` / `RequestDetailService`.

---

## Autorización de pedidos

### `PUT /api/authorizations/{request_id}` — corrección, días anteriores y concurrencia

- **Cambios sobre la Etapa 1:**
  1. Un pedido **ya autorizado** puede volver a editarse si es de la fecha actual o futura y **ninguna** de sus comidas fue entregada.
  2. El detalle incluye `updated_at`; el `PUT` debe reenviarlo (concurrencia optimista).
- **Rol(es) / permiso:** Servicio de Alimentación (`authorization_update`).
- **Entrada (JSON):**

```json
{
  "updated_at": "2026-11-12T15:30:00+00:00",
  "authorizations": [
    { "request_detail_id": 1, "is_authorized": true },
    { "request_detail_id": 2, "status": "Rechazada" }
  ]
}
```

`updated_at` es **obligatorio**. Cada ítem acepta `is_authorized` (bool) **o** `status` (`Autorizada` / `Rechazada`).

Forma del portal: el objeto de arriba. Por compatibilidad el endpoint también acepta una **lista** en la raíz (equivalente a `authorizations`); sin `updated_at` en ese caso el DTO responde **422**. No usa `read_json_object` porque el body puede ser lista u objeto.

- **Salida (200):** resumen del pedido actualizado, por ejemplo:

```json
{
  "message": "...",
  "order_id": 10,
  "status": "Autorizado",
  "updated_at": "...",
  "rejection_reason": null,
  "totals": { }
}
```

- **Reglas de negocio:**
  - Cada corrección conserva lo pedido, recalcula lo autorizado y registra usuario, fecha/hora y estado anterior (`previous_status`) de cada solicitud modificada.
  - Días anteriores: no se autorizan ni se corrigen.
  - Un pedido **rechazado** no se autoriza.
  - Si el pedido cambió después de abrirlo (p. ej. el Jefe agregó personas), no se registra la autorización: hay que revisar la versión actual.
  - Para dejar sin efecto un autorizado: marcar solicitudes como no autorizadas en este `PUT` (no usar `reject`).
- **Errores:**
  - **400** (`invalid_json`) si el cuerpo está ausente, es ilegible o es `null`.
  - **400** (`bad_request`) si el JSON no es lista ni objeto, o si la lista de ítems falta / está vacía.
  - **422** si falta `updated_at` o los ítems no cumplen el DTO (Pydantic).
  - **409** si el día ya pasó, si alguna comida fue entregada, si el pedido está rechazado, o si `updated_at` no coincide con el del pedido.
  - **404** si el pedido no existe; **403** sin permiso.
- **Implementación:** `web/api/authorizations.py` → `authorize_order`; DTO `OrderAuthorizationDTO`.

### `POST /api/authorizations/{request_id}/reject` — motivo obligatorio

- **Cambio:** el motivo es obligatorio y se guarda en el pedido. `GET /api/requests/{request_id}` y el detalle de autorización exponen `rejection_reason` y `updated_at`.
- **Rol(es) / permiso:** Servicio de Alimentación (`authorization_reject`).
- **Entrada (JSON):** `{ "reason": "texto obligatorio" }` (máx. 500 caracteres; no puede ser solo espacios).
- **Salida (200):**

```json
{
  "message": "El pedido ha sido rechazado completamente.",
  "order_id": 10,
  "status": "Rechazado",
  "reason": "texto obligatorio",
  "rejection_reason": "texto obligatorio",
  "updated_at": "...",
  "totals": { }
}
```

- **Reglas de negocio:**
  - No se rechazan pedidos de días anteriores, ya rechazados ni **ya autorizados**.
  - No se usa `reject` para deshacer un autorizado (ver `PUT` arriba: marcar solicitudes como no autorizadas).
- **Errores adicionales:**
  - **400** (`invalid_json`) si el cuerpo está ausente, es ilegible o es `null`.
  - **400** (`bad_request`) si el JSON no es un objeto `{...}`.
  - **422** (`validation_error`) si falta el motivo o está en blanco (DTO / Pydantic).
  - **409** si el día ya pasó, ya estaba rechazado, ya estaba autorizado, o tiene entregas.
  - **404** / **403** habituales.
- **Implementación:** `web/api/authorizations.py` → `reject_order` (`read_json_object` + `OrderRejectDTO`).

### `GET /api/authorization-dates` — fechas con pedidos

- **Tipo:** endpoint nuevo.
- **Rol(es) / permiso:** Servicio de Alimentación (`authorization_index` **y** chequeo de rol Alimentación).
- **Entrada (query):**
  - `start_date` / `fecha_desde` y `end_date` / `fecha_hasta` (**obligatorios**, `YYYY-MM-DD`)
  - opcional: `sector_id` / `sector`, `status` / `estado`
- **Salida (200):**

```json
{
  "data": [
    {
      "date": "2026-11-13",
      "pending": 2,
      "authorized": 1,
      "rejected": 0,
      "total": 3
    }
  ]
}
```

Solo entran fechas con al menos un pedido. El filtro `pendiente` contempla Confirmado y En Revisión.

- **Reglas:** sirve para marcar el calendario y navegar solo entre días con datos.
- **Errores:** **400** si falta el rango, el rango es inválido o `status` no es un estado de pedido (`confirmado`, `en revisión`, `autorizado`, `rechazado`) ni `pendiente`. Acá `todos` no apaga el filtro: es un estado inválido. **403** si no es Alimentación.
- **Implementación:** `web/api/authorizations.py` → `list_authorization_dates`.

### `POST /api/resident-lunches` — almuerzos de residentes

- **Tipo:** endpoint nuevo.
- **Rol(es) / permiso:** Servicio de Alimentación (`authorization_update` **y** chequeo de rol Alimentación).
- **Entrada (JSON):**

```json
{
  "date": "2026-11-13",
  "excluded_person_ids": [12, 15]
}
```

También acepta rango `start_date`/`end_date` (o `fecha` / `fecha_desde`/`fecha_hasta`) y aliases de excluidos (`excluded_ids`, `person_ids`, `excluir`).

- **Salida (200):**

```json
{
  "message": "Generación de almuerzos de residentes completada.",
  "start_date": "2026-11-13",
  "end_date": "2026-11-13",
  "processed_at": "2026-11-12T18:00:00+00:00",
  "authorizer_id": 3,
  "generated_count": 40,
  "omitted_count": 2,
  "omitted": [
    {
      "person_id": 12,
      "person_name": "...",
      "dni": "...",
      "date": "2026-11-13",
      "reason": "Excluido manualmente."
    }
  ]
}
```

Motivos típicos en `omitted`: exclusión manual, ya tiene el almuerzo ese día (el ítem suma `sector_id` y `sector_name`), o sin tipo de menú asignado.

- **Reglas de negocio:**
  - Genera una solicitud de **almuerzo ya autorizada** por cada residente activo y cada fecha del rango.
  - **No** consume cupos de ningún sector.
  - Omite excluidos y a quien ya tenga el almuerzo ese día en un pedido de sector.
  - Se guardan en el pedido del día del sector **Residentes** (creado por el Administrador / seed; sin jefes ni cupos). Si el pedido del día ya existe, solo agrega los que falten.
  - Registra fecha, hora y usuario que ejecutó la operación.
  - No acepta fechas pasadas.
  - En resúmenes, estos almuerzos se cuentan en `resident_lunches` (aparte de Regular/Excepción), aunque internamente la vianda se persista con condición Regular.
- **Errores:**
  - **400** (`invalid_json`) si el cuerpo está ausente, es ilegible o es `null`.
  - **400** (`bad_request`) si el JSON no es un objeto `{...}`.
  - **422** si el rango es inválido o incluye fechas pasadas (DTO / Pydantic). El cliente ve 422, no el 400 homónimo del servicio.
  - **400** si el rango supera **366 días** inclusive, si no existe el sector Residentes activo, o si falta el tipo de comida Almuerzo en el catálogo.
  - **403** si no es Alimentación.
- **Implementación:** `web/api/authorizations.py` → `generate_resident_lunches` (`read_json_object` + `ResidentLunchesDTO`).

---

## Cupos por sector

### `PUT /api/quotas/{quota_id}` — validación de la nueva cantidad

- **Cambio sobre la Etapa 1:** se **elimina** el error 400 cuando la nueva cantidad es menor a lo ya entregado en el período. El cupo nuevo solo aplica a pedidos posteriores; no reescribe pedidos ni entregas existentes.
- **Rol(es) / permiso:** Servicio de Alimentación (`quota_update`).
- **Entrada:** puede mandar solo `amount` / `quantity` / `cantidad`; si faltan `sector_id` o `meal_type_id`, se completan desde el cupo actual. Tope de cantidad: **≤ 999**.
- **Errores (vigentes):**
  - **400** (`invalid_json` / `bad_request`) si el cuerpo no es un objeto JSON válido (vía `read_json_object`).
  - **422** (`validation_error`) si la cantidad no es mayor que cero / supera el tope, el sector está inactivo, o el DTO/servicio rechaza los datos.
  - **404** si el cupo no existe.
  - **409** (`conflict`) si ya existe otro cupo para el mismo sector y tipo de comida.
- **Implementación:** `web/api/quotas.py` → `update_quota` (`read_json_object` + DTO); `QuotaService.update` ya no compara con entregas del día.

---

## Entregas

### `POST /api/deliveries` — tipo de menú y responsable del retiro

- **Cambio:** la entrada **ya no incluye** (o se ignora) el tipo de menú entregado. El servidor lo toma de la solicitud autorizada.
- **Rol(es) / permiso:** Sector Comedor (`delivery_new`).
- **Entrada (JSON) — forma principal del portal:**

```json
{
  "person_ids": [1, 2, 3],
  "meal_type_id": 2,
  "meal_date": "2026-11-12",
  "pickup_person_id": 1
}
```

`meal_date` es opcional (por defecto hoy). Tercero no registrado:

```json
{
  "person_ids": [1, 2],
  "meal_type_id": 2,
  "pickup_dni": "30111222",
  "pickup_person": "Juan Pérez"
}
```

También se aceptan `request_detail_ids` (u alias `items`) en lugar de `person_ids` + comida.

- **Salida (201):** mensaje + lista `deliveries` (y `delivery` si hay una sola); header `Location` al primer id.
- **Reglas de negocio:**
  - Una sola persona → ella es el responsable por defecto.
  - Varias → responsable obligatorio: `pickup_person_id` de una incluida, o tercero con DNI (7 u 8 dígitos) y nombre.
  - Solo fecha de hoy; entrega nominada aunque retire otro.
  - Sin autorización vigente → **400**.
  - Misma comida ya entregada → **409** nombrando persona y comida; `fields.request_detail_id` es la lista con el id de esa vianda.
- **Errores adicionales:**
  - **400** (`invalid_json` / `bad_request`) si el cuerpo no es un objeto JSON válido (vía `read_json_object`).
  - **400** si no hay autorización vigente (u otras reglas de negocio mapeadas a `DeliveryBadRequestError`).
  - **422** si falta el responsable en un retiro de varias personas, el DNI es inválido o el objeto no cumple el DTO. La fecha que no es hoy (o una vianda de otro día) también es **422** (`DeliveryValidationError`).
  - **409** conflicto de entrega duplicada (`fields.request_detail_id`).
  - **403** sin permiso / fuera de alcance.
- **Implementación:** `web/api/deliveries.py` → `create_delivery` (`read_json_object` + `DeliveryCreateDTO` + `DeliveryService.create_deliveries`).

---

## Resúmenes

Contrato que usa el módulo **Reportes y Estadísticas** del portal (`/reportes`). `requests`, `authorizations` y `deliveries` comparten filtros, condición Regular/Excepción, almuerzos de Residentes aparte y `formato=csv` (ver [Exportaciones](#exportaciones)). `overview` devuelve esos tres cortes juntos.

### `GET /api/summaries/overview` — panel de reportes (un solo `_select`)

- **Uso:** pantalla `/reportes` del portal. Evita 5 consultas repetidas del mismo universo.
- **Permiso:** `summary_delivery_index` (Alimentación).
- **Entrada:** mismos filtros comunes que los tres summaries, incluido el tope de 366 días. `agrupamiento` acá solo vale `dia` | `semana` | `mes` (evolución; si falta, `dia`). `formato=csv` → **400**.
- **Salida JSON:**

```json
{
  "requests": { "...": "igual que GET /api/summaries/requests sin agrupamiento" },
  "authorizations": { "...": "igual que GET /api/summaries/authorizations" },
  "deliveries": { "...": "igual que GET /api/summaries/deliveries" },
  "by_sector": { "...": "igual que GET /api/summaries/requests?agrupamiento=sector" },
  "evolution": { "...": "igual que GET /api/summaries/requests?agrupamiento=dia|semana|mes" }
}
```

### `GET /api/summaries/requests`, `/authorizations`, `/deliveries` — reportes consolidados

- **Cambio sobre la Etapa 1:** filtro opcional por condición (`regular` | `excepcion` | `todas`), agrupamientos estadísticos (incluida `condicion`), totales separados de regulares / excepciones / almuerzos de residentes, y filtro por estado del pedido (`status` / `estado`).
- **Rol(es) / permiso:**
  - `summary_request_index` — Jefe de Servicio (solo su sector) y Servicio de Alimentación
  - `authorization_index` — resumen de autorizaciones (Alimentación)
  - `summary_delivery_index` — resumen de entregas (Alimentación)
- **Entrada (query, común a los tres):**

| Parámetro | Obligatorio | Descripción |
| --- | --- | --- |
| `start_date` / `fecha_desde`, `end_date` / `fecha_hasta` | no en JSON; **sí** en CSV | Rango `YYYY-MM-DD`. Si vienen las dos, `end_date` ≥ `start_date` y a lo sumo **366 días** inclusive |
| `sector_id` / `sector` | no | En `requests`, el Jefe **no** elige: se fuerza el de su usuario |
| `meal_type_id` / `meal_type`, `menu_type_id` / `menu_type` | no | Filtros de catálogo |
| `condicion` / `condition` | no | `regular`, `excepcion`/`excepción`, `todas` (vacío o `todas` = sin filtro) |
| `agrupamiento` / `group_by` | no | `dia`, `semana`, `mes`, `sector`, `comida`, `menu`, `condicion` (aliases EN: `day`, `week`, `month`, `meal`, `condition`) |
| `status` / `estado` | no | Estado del pedido. `pendiente` = Confirmado + En Revisión. `todos` / `todas` / `all` = sin filtro. Otro valor → **400** |
| `formato` | no | Ver [Exportaciones](#exportaciones) |

- **Salida JSON — `GET /api/summaries/requests` (sin agrupamiento):**

```json
{
  "total_requested": 120,
  "regular": 90,
  "exception": 20,
  "resident_lunches": 10,
  "by_meal": { "Almuerzo": 50 },
  "by_menu": { "Común": 80 }
}
```

`by_meal` / `by_menu` son mapas `nombre → cantidad`.

- **Salida JSON — `GET /api/summaries/authorizations` (sin agrupamiento):**

```json
{
  "total_requested": 120,
  "total_authorized": 100,
  "difference": 20,
  "regular": 90,
  "exception": 20,
  "resident_lunches": 10,
  "by_meal": {
    "Almuerzo": { "requested": 50, "authorized": 45, "difference": 5 }
  },
  "by_menu": {
    "Común": { "requested": 80, "authorized": 70, "difference": 10 }
  }
}
```

`difference` = pedidas − autorizadas. `regular`, `exception` y `resident_lunches` salen de lo pedido (suman `total_requested`), no de lo autorizado.

- **Salida JSON — `GET /api/summaries/deliveries` (sin agrupamiento):**

```json
{
  "total_authorized": 100,
  "total_delivered": 85,
  "difference": 15,
  "regular": 75,
  "exception": 15,
  "resident_lunches": 10,
  "by_meal": {
    "Almuerzo": { "authorized": 45, "delivered": 40, "difference": 5 }
  },
  "by_menu": {
    "Común": { "authorized": 70, "delivered": 60, "difference": 10 }
  }
}
```

El **universo** de entregas son solo las viandas con autorización en estado Autorizada. `difference` = autorizadas − entregadas. No hay `total_requested`. `regular`, `exception` y `resident_lunches` se cuentan dentro de las autorizadas (suman `total_authorized`), no de las entregadas.

- **Salida con `agrupamiento` (ejemplo de `requests`):** además de los totales globales, `"agrupamiento": "<valor>"` y `"groups"` ordenado por `key`. No incluye `by_meal` ni `by_menu`. Autorizaciones repiten `requested` / `total_requested` y suman `authorized` y `difference`. Entregas usan `authorized`, `delivered`, `total_authorized` y `total_delivered`, sin `requested`:

```json
{
  "agrupamiento": "semana",
  "total_requested": 120,
  "regular": 90,
  "exception": 20,
  "resident_lunches": 10,
  "groups": [
    {
      "key": "2026-11-16",
      "requested": 40,
      "regular": 30,
      "exception": 8,
      "resident_lunches": 2
    }
  ]
}
```

Campos por grupo:

| Endpoint | Campos de cada grupo |
| --- | --- |
| `requests` | `requested`, `regular`, `exception`, `resident_lunches` |
| `authorizations` | `requested`, `authorized`, `difference`, `regular`, `exception`, `resident_lunches` |
| `deliveries` | `authorized`, `delivered`, `difference`, `regular`, `exception`, `resident_lunches` |

Claves de agrupamiento:

| `agrupamiento` | `key` |
| --- | --- |
| `dia` | `YYYY-MM-DD` de la vianda |
| `semana` | lunes ISO de esa semana (`YYYY-MM-DD`); el portal etiqueta «Semana del dd/mm/aaaa» |
| `mes` | `YYYY-MM` |
| `sector` | nombre del sector del **pedido** (los almuerzos de Residentes aparecen como sector «Residentes») |
| `comida` / `menu` | nombre del tipo de comida / menú |
| `condicion` | `Regular`, `Excepcion` o `Residentes` (solo el almuerzo del sector Residentes) |

- **Reglas de negocio:**
  - Una vianda cuenta como `resident_lunches` si el sector del pedido se llama «Residentes» (case-insensitive) **y** la comida es Almuerzo, aunque el campo `condition` persistido diga Regular.
  - `resident_lunches` **no** suma en `regular` ni en `exception`. Filtrar `condition=regular` o `condition=excepcion` también los deja afuera.
  - Vacío / `todas` en condición = sin filtro de condición (sí incluye residentes).
  - `status` vacío, `todos`, `todas` o `all` no filtra. `pendiente` = Confirmado + En Revisión. También valen `en revision` y `en revisión`. Cualquier otro valor → **400** (`fields.status`).
  - El rango de fechas en JSON es opcional; sin fechas se resume sobre lo que haya (el portal siempre manda rango). Con las dos fechas, el rango no puede superar 366 días inclusive.
- **Errores:**
  - **400** si condición, agrupamiento, fechas, el tope de 366 días o `sector_id` son inválidos, o si `status` no es un estado conocido.
  - **403** si el Jefe no tiene sector asignado (`requests`) o sin permiso.
  - En CSV aplican además las reglas de [Exportaciones](#exportaciones).
- **Implementación:** `web/api/summaries.py` → `get_requests_summary` / `get_authorizations_summary` / `get_deliveries_summary`; lógica en `core/services/summary_service.py`.

---

## Exportaciones

### `GET /api/authorized-meals` y `GET /api/summaries/*` — `formato=csv`

- **Cambio:** parámetro opcional `formato=csv`. Devuelve el resultado completo de los filtros, **sin paginación**, como archivo CSV (`text/csv; charset=utf-8`, con BOM UTF-8 para Excel).
- **Rol(es):** Servicio de Alimentación. El CSV exige ese rol aunque el JSON de `authorized-meals` también lo use Comedor, y aunque el JSON de `summaries/requests` también lo use el Jefe.
- **Entrada común:** `formato=csv` + rango `start_date`/`fecha_desde` y `end_date`/`fecha_hasta` **obligatorios** (`end_date` ≥ `start_date`). En los resúmenes el rango no puede superar **366 días** inclusive; `authorized-meals` no tiene ese tope. El resto de filtros es el de cada endpoint.
- **Salida común:** body CSV + `Content-Disposition: attachment; filename=...`.

#### `GET /api/authorized-meals?formato=csv`

- **Filtros CSV:** `dni`, `nombre`/`name`/`nya`, `sector_id`/`sector`, `meal_type_id`/`meal_type`, `menu_type_id`/`menu_type`, `condition`/`condicion`, `status`/`estado`.
- **Nota vs JSON:** el listado JSON exige al menos un filtro (fecha, DNI, nombre, sector, comida, menú o condición), pagina, y sí lee `menu_type_id` y `condition`. `pending_only` es solo del JSON. `status` lo aplica el CSV, no el listado. En este CSV `pendiente` es solo Confirmado (no incluye En Revisión). Un `status` inválido → **400**.
- **Universo:** viandas con autorización Autorizada en el rango.
- **Filas:** una por persona. Comidas en `Sí` / `No`. Nombre como `Apellido, Nombre`. Si en el rango hay más de un sector o tipo de menú, se listan separados por coma.
- **Encabezados:** `apellido y nombre`, `DNI`, `sector`, `desayuno`, `almuerzo`, `merienda`, `cena`, `tipo de menú`.
- **Filename (backend):** `comidas-autorizadas.csv`.
- **Implementación:** `web/api/authorizations.py` → `list_authorized_meals`; filas en `AuthorizationService.export_authorized_meals_rows`.

#### `GET /api/summaries/{requests|authorizations|deliveries}?formato=csv`

- **Contenido:** las mismas cifras del JSON del resumen (totales + desglose), con **encabezados en español**:

```text
agrupamiento,tipo,nombre,pedidas,autorizadas,entregadas,diferencia,regulares,excepciones,almuerzos_residentes
```

- **Filas:**
  1. Siempre una fila `tipo=total` (`nombre` vacío) con los totales globales.
  2. Con `agrupamiento`: una fila `tipo=grupo` por cada `groups[].key` (ordenadas).
  3. Sin `agrupamiento`: filas `tipo=comida` (desde `by_meal`) y `tipo=menú` (desde `by_menu`).
  - Columnas no aplicables quedan vacías (no en cero).
- **Filenames (backend / `Content-Disposition`):** `resumen-pedidos.csv`, `resumen-autorizaciones.csv`, `resumen-entregas.csv`.
- **Portal:** fuerza el nombre local `reportes-pedidos|autorizaciones|entregas-<desde>-<hasta>.csv` al descargar (`portal/src/services/summaries.js`). El CSV del portal replica el JSON del último «Aplicar» (sin `agrupamiento` de sector/evolución: esos cortes viven en la UI; el backend sí admite `agrupamiento=sector|dia|semana|mes` si se pide).
- **Implementación:** `SummaryService.csv_table` + `generate_csv_bytes`.

- **Errores adicionales (ambos CSV):**
  - **400** si falta el rango, el rango es inválido, las fechas/filtros no parsean o `formato` ≠ `csv`. En resúmenes, también si supera 366 días.
  - **403** si el rol no es Servicio de Alimentación.

---

## Criterios transversales (sin cambio de forma)

| Tema | Comportamiento Etapa 2 |
| --- | --- |
| Autenticación | Bearer JWT en `Authorization`, salvo `login`, `google`, `configuration` y `health` (esas rutas no exigen token; login/Google **sí** entran al 503 de mantenimiento) |
| Mantenimiento | Solo `configuration` y `health` en 200. Resto de `/api` en **503** (login, Google, logout, `/me`, …). Mensaje vacío en BD → mismo default en config y 503. Bypass: sesión Flask con `setting_update`; `OPTIONS`; login Flask de la app privada |
| Permisos | Catálogo `modulo_accion` / `role_permission`; el permiso de cada ruta está en las fichas y en el índice rápido |
| Rutas nuevas (permiso) | `authorization-dates` → `authorization_index` + rol Alimentación; `resident-lunches` → `authorization_update` + rol Alimentación |
| Alcance Jefe | Sector forzado en pedidos, personal, cupos de consulta y `GET /api/summaries/requests`; nunca confiar en `sector_id` del cliente para operar otro sector |
| Fechas en API | `YYYY-MM-DD`; datetimes ISO (UTC en persistencia). El corte y el «hoy» de autorizaciones y entregas usan la fecha calendario de `America/Argentina/Buenos_Aires` |
| Validación | Cliente mejora UX; el servidor siempre valida (Pydantic + servicios) |
| Errores JSON | Sobre uniforme vía `api_error`; body-objeto con `read_json_object` (ilegible/`null` → 400 `invalid_json`, no-objeto → 400 `bad_request`, DTO → 422). Excepción: `PUT /api/authorizations/{id}` acepta lista u objeto a mano. El modal Jinja sigue con `success`/`errors` |

---

## Índice rápido

| Recurso | Estado Etapa 2 | Permiso / acceso |
| --- | --- | --- |
| `POST /api/auth/login` | Etapa 1 | Público (roles portal); **503** en mantenimiento |
| `POST /api/auth/google` | Nuevo | Público (roles portal al emitir JWT); **503** en mantenimiento |
| `GET /api/configuration` | Ampliado (público + horarios/corte/mantenimiento) | Ninguno; **200** también en mantenimiento |
| `GET /api/health` | Nuevo (kiosco) | Ninguno; **200** también en mantenimiento |
| Personal del sector sin `fecha` | Cambio / aclaración | `personnel_show` |
| `POST/PUT/DELETE /api/requests` (pedido/día, PUT un día, periodicidad↔rango, cupo, corte, excepciones, 409 si la comida ya está en otro pedido) | Ampliado | `order_*` |
| `PUT /api/authorizations/{id}` (corrección, días previos, `updated_at`) | Ampliado | `authorization_update` |
| `POST /api/authorizations/{id}/reject` (motivo obligatorio) | Ampliado | `authorization_reject` |
| `GET /api/authorization-dates` | Nuevo | `authorization_index` + rol Alimentación |
| `POST /api/resident-lunches` | Nuevo | `authorization_update` + rol Alimentación |
| `PUT /api/quotas/{id}` (sin comparar con entregado) | Ampliado | `quota_update` |
| `POST /api/deliveries` (responsable, sin menú del cliente) | Ampliado | `delivery_new` |
| `GET /api/summaries/overview` (un solo select; evolución `dia`\|`semana`\|`mes`; sin CSV) | Nuevo | `summary_delivery_index` |
| `GET /api/summaries/requests\|authorizations\|deliveries` (condición, residentes, estado, agrupamientos, tope 366 días, formas JSON distintas) | Ampliado | `summary_request_index` / `authorization_index` / `summary_delivery_index` |
| `formato=csv` en authorized-meals y summaries (headers ES, BOM, rango obligatorio) | Ampliado | Solo Alimentación (rol explícito) |
