# Arquitectura de Excepciones de Dominio y Manejo Centralizado de Errores

Este documento describe el diseño del sistema de **Excepciones de Dominio** (`src/core/exceptions/`) y de los **Manejadores Centralizados de Error** (`src/web/handlers/error.py`), garantizando el **Principio de Responsabilidad Única (SRP)**, código desacoplado y respuestas HTTP uniformes tanto para la API REST como para la interfaz Web tradicional.

---

## 1. El Problema que Resuelve (Separación de Responsabilidades)

Antes de esta arquitectura, cada controlador de la API y de la Web asumía múltiples responsabilidades incompatibles:
1. Recibir la petición HTTP y parsear parámetros.
2. Capturar manualmente de 4 a 6 tipos de excepciones distintas en bloques `try...except` repetitivos.
3. Formatear artesanalmente respuestas JSON de error o lidiar con fallos inesperados.
4. Si un error 404 o 500 ocurría fuera de un endpoint protegido (por ejemplo, una URL de la API mal escrita), Flask respondía por defecto con plantillas HTML de Jinja (`render_template("error.html")`), rompiendo el contrato de los clientes de la API REST que esperan JSON.

### Distribución de Responsabilidades en Dos Capas:
- **Capa de Servicios (`src/core/services/`)**: Únicamente evalúa reglas de negocio y, si alguna se viola, levanta excepciones semánticas de dominio heredadas de una jerarquía común (`src/core/exceptions/`). No conoce conceptos HTTP ni Flask.
- **Capa 1 — Manejo Contextual en Controladores (`src/web/controllers/` y `src/web/api/`)**:
  - **En la Web Privada (`users`, `sectors`, `personnel`)**: Atrapan la validación (`ValidationError` / excepciones de dominio) para dar feedback inmediato al usuario: si la petición proviene de un modal (`wants_json()` = `True`), devuelven `422 Unprocessable Entity` con `{"success": false, "errors": {...}}`; si proviene de un formulario tradicional, agregan mensajes `flash()` y redirigen (`redirect`).
  - **En la API REST (`requests`, `authorizations`, `deliveries`, `quotas`, `personnel`)**: Atrapan las excepciones previsibles y devuelven el código de cada caso: **400** `invalid_json` si el cuerpo está ausente, es ilegible o es `null`; **400** `bad_request` si el JSON no es un objeto `{...}` (array, string, etc.; vía `read_json_object`) o si el filtro de la query es inválido; **422** `validation_error` si ya hay un objeto y no cumple el DTO (Pydantic) o una `ValidationError` de dominio; **403**, **404** y **409** para permiso, ausencia y conflicto. El detalle va en el cuerpo. Excepción: `PUT /api/authorizations/{id}` acepta lista u objeto a mano (no usa `read_json_object`).
- **Capa 2 — Red de Contención Centralizada (`src/web/handlers/error.py`)**:
  - Actúa como la **red de seguridad global (fallback)** para todo lo que no haya sido capturado en los controladores: rutas inexistentes (`404`), métodos no permitidos (`405`), excepciones de dominio que se escapen sin atrapar, y errores internos no controlados (`500`).
  - **Diferenciación de canal:** Si la petición es hacia `/api/*` o pide JSON (`wants_json()`), responde con el sobre estándar JSON `{"error": {"code": "...", "message": "..."}}`, garantizando que la API **nunca** devuelva una plantilla HTML. Si es una petición Web HTML tradicional, renderiza la plantilla amigable de error (`error.html`).

---

## 2. Jerarquía de Excepciones de Dominio (`src/core/exceptions/`)

Todas las excepciones del sistema se encuentran centralizadas en `src/core/exceptions/` y derivan de clases base semánticas:

```mermaid
classDiagram
    class Exception
    class AppException {
        +str message
    }
    class ValidationError {
        +dict|str errors
    }
    class NotFoundError {
        +str message
    }
    class ConflictError {
        +str message
    }
    class ForbiddenError {
        +str message
    }

    Exception <|-- AppException
    AppException <|-- ValidationError
    AppException <|-- NotFoundError
    AppException <|-- ConflictError
    AppException <|-- ForbiddenError

    ValidationError <|-- AuthorizationValidationError
    ValidationError <|-- DeliveryValidationError
    ValidationError <|-- OrderValidationError
    ValidationError <|-- PersonnelValidationError
    ValidationError <|-- QuotaValidationError
    ValidationError <|-- SectorValidationError
    ValidationError <|-- UserValidationError

    NotFoundError <|-- AuthorizationNotFoundError
    NotFoundError <|-- DeliveryNotFoundError
    NotFoundError <|-- PersonnelNotFoundError
    NotFoundError <|-- QuotaNotFoundError
    NotFoundError <|-- SectorNotFoundError
    NotFoundError <|-- SettingNotFoundError
    NotFoundError <|-- UserNotFoundError

    ConflictError <|-- AuthorizationConflictError
    ConflictError <|-- DeliveryConflictError

    ForbiddenError <|-- AuthorizationForbiddenError
    ForbiddenError <|-- DeliveryForbiddenError
    ForbiddenError <|-- PersonnelForbiddenError
    ForbiddenError <|-- QuotaForbiddenError
```

### Organización de Módulos en Disco:
```text
admin/src/core/exceptions/
├── __init__.py          # Exporta todas las excepciones para importación limpia
├── base.py              # AppException, ValidationError, NotFoundError, ConflictError, ForbiddenError
├── auth.py              # AuthError
├── authorization.py     # AuthorizationValidationError, AuthorizationNotFoundError, AuthorizationConflictError, AuthorizationForbiddenError
├── delivery.py          # DeliveryValidationError, DeliveryNotFoundError, DeliveryConflictError, DeliveryForbiddenError
├── order.py             # OrderValidationError
├── personnel.py         # PersonnelValidationError, PersonnelNotFoundError, PersonnelForbiddenError
├── quota.py             # QuotaValidationError, QuotaNotFoundError, QuotaForbiddenError
├── sector.py            # SectorValidationError, SectorNotFoundError
├── system_setting.py    # SettingNotFoundError
└── user.py              # UserValidationError, UserNotFoundError
```

---

## 3. Mapeo Automático a Códigos HTTP

El manejador centralizado traduce cada tipo de excepción al estado HTTP del contrato. Un **objeto** JSON que no cumple el contrato responde **422** `validation_error`. Antes de llegar acá, los controladores (vía `read_json_object` / `api_error`) responden **400** `invalid_json` si el cuerpo está ausente, es ilegible o es `null`; **400** `bad_request` si el JSON no es un objeto `{...}` o si el filtro de la query es inválido. El 422 queda solo para validación sobre un objeto ya parseado.

| Tipo de Excepción | Código HTTP | Significado en el Sistema | Estructura JSON (API) |
|---|:---:|---|---|
| `ValidationError` | `422 Unprocessable Entity` | El JSON ya se leyó y una regla de negocio sobre esos datos no se cumple. | `{"error": {"code": "validation_error", "message": "...", "fields": {...}}}` |
| `PydanticValidationError` | `422 Unprocessable Entity` | El JSON ya se leyó y no cumple el esquema del DTO. | `{"error": {"code": "validation_error", "message": "Datos de entrada inválidos.", "fields": {...}}}` |
| `ForbiddenError` | `403 Forbidden` | Usuario autenticado pero sin rol ni permisos para la operación. | `{"error": {"code": "forbidden", "message": "..."}}` |
| `NotFoundError` | `404 Not Found` | El recurso solicitado (pedido, persona, sector, cupo) no existe. | `{"error": {"code": "not_found", "message": "..."}}` |
| `ConflictError` | `409 Conflict` | Conflicto con el estado (pedido ya autorizado/rechazado, comida ya entregada). | `{"error": {"code": "conflict", "message": "..."}}` |
| `HTTPException` / `Exception` | `500 / HTTP Code` | Error interno o código de error nativo de Werkzeug/Flask. | `{"error": {"code": "internal_error", "message": "..."}}` |

---

## 4. Detección de canal (HTML, JSON de la interfaz, API)

El criterio vive en un solo lugar: [`src/web/helpers/http.py`](../src/web/helpers/http.py), función `wants_json()`.

```python
def wants_json() -> bool:
    """True si Accept prefiere application/json por encima de text/html."""
```

Mira el header `Accept`, no `X-Requested-With` ni `request.is_json`. Ese último describe el cuerpo (`Content-Type`): los modales envían `FormData`, no JSON. Si no hay `Accept`, o si `application/json` y `text/html` empatan en calidad, gana HTML (navegación normal y `*/*`).

| Quién lo usa | Cuándo responde JSON | Cuerpo |
|---|---|---|
| Controladores de la app privada (`users`, `personnel`, `sectors`) | El modal manda `Accept: application/json` al mismo endpoint del formulario | `{"success": false, "errors": {...}}` con **422** si falla la validación. `{"success": true, "redirect": "..."}` con **200** si guarda. Si no pide JSON, `render_template` / `redirect`. |
| `login_required` / `permission_required` ([`src/web/helpers/auth.py`](../src/web/helpers/auth.py)) | El mismo `Accept` | **401** sin sesión (`errors.form` + `redirect` al login). **403** sin permiso (`errors.form`). La navegación HTML sigue redirigiendo al login o a la página 403. |
| `_is_api_request()` en [`src/web/handlers/error.py`](../src/web/handlers/error.py) | Ruta `/api/*`, o `wants_json()` cuando el error no lo respondió el controlador (404, 500, excepción de dominio) | Sobre de la API: `{"error": {"code": "...", "message": "..."}}`. |

Ese JSON de los modales es interno de la interfaz de administración. No es la API: la API vive en `web/api/`, se autentica con JWT y no debe llamarse desde la app privada (sesión).

No hay token CSRF. La cookie de sesión usa `SameSite=Lax`; el `fetch` del mismo origen la envía sola y no tiene que adjuntar un token.

---

## 5. Reglas de Uso para Desarrolladores

1. **Imports estrictamente arriba de todo**:
   Nunca usar imports en línea dentro de funciones.
   ```python
   # ✅ Correcto (al inicio del archivo)
   from core.exceptions.authorization import AuthorizationNotFoundError
   from core.services.authorization_service import AuthorizationService
   ```

2. **Acceso entre módulos a través de Servicios**:
   Un módulo solo puede consumir entidades de otro módulo a través del **Servicio** de este último, **nunca a través de su Repositorio**.
   ```python
   # ✅ Correcto en AuthorizationService
   from core.services.order_service import OrderService
   from core.services.personnel_service import PersonnelService

   # ❌ Incorrecto (prohibido cruzar repositorios)
   from core.repositories.order_repository import OrderRepository
   ```

3. **Lanzar excepciones de dominio en los servicios**:
   ```python
   if not order:
       raise AuthorizationNotFoundError(f"El pedido con ID {order_id} no existe.")
   ```

4. **Manejo Contextual vs. Red de Contención Global**:
   - En la Web, los controladores deben atrapar la validación para informar los errores al usuario (modales con 422 o mensajes flash con redirect). Si un error de validación llegara al manejador global, el usuario vería una pantalla completa de `error.html` en lugar de poder corregir sus datos en el formulario.
   - En la API, el manejador global garantiza que cualquier excepción no capturada siempre salga como JSON válido (nunca HTML), mientras que los controladores capturan los casos específicos del negocio exigidos por el Enunciado §9 (como 409 ante duplicados o modificaciones no permitidas).

5. **No agregar un logger en cada `except`**:
   El registro de respuestas 4xx y 5xx vive en un solo `after_request`, registrado en `create_app`. El detalle está en [LOGS.md](./LOGS.md).

