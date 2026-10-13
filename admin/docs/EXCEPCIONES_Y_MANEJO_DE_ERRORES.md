# Arquitectura de Excepciones de Dominio y Manejo Centralizado de Errores

Este documento describe el diseño del sistema de **Excepciones de Dominio** (`src/core/exceptions/`) y de los **Manejadores Centralizados de Error** (`src/web/handlers/error.py`), garantizando el **Principio de Responsabilidad Única (SRP)**, código desacoplado y respuestas HTTP uniformes tanto para la API REST como para la interfaz Web tradicional.

---

## 1. El Problema que Resuelve (Separación de Responsabilidades)

Antes de esta arquitectura, cada controlador de la API y de la Web asumía múltiples responsabilidades incompatibles:
1. Recibir la petición HTTP y parsear parámetros.
2. Capturar manualmente de 4 a 6 tipos de excepciones distintas en bloques `try...except` repetitivos.
3. Formatear artesanalmente respuestas JSON de error o lidiar con fallos inesperados.
4. Si un error 404 o 500 ocurría fuera de un endpoint protegido (por ejemplo, una URL de la API mal escrita), Flask respondía por defecto con plantillas HTML de Jinja (`render_template("error.html")`), rompiendo el contrato de los clientes de la API REST que esperan JSON.

### Nueva Distribución de Responsabilidades:
- **Capa de Servicios (`src/core/services/`)**: Únicamente evalúa reglas de negocio y, si alguna se viola, levanta excepciones semánticas de dominio heredadas de una jerarquía común. No conoce conceptos HTTP ni Flask.
- **Capa de Controladores / Endpoints (`src/web/api/` y `src/web/controllers/`)**: Solo se ocupa del "camino feliz": recibe la petición, valida la entrada con DTOs, invoca al servicio y retorna el resultado (`200 OK` / `201 Created`). No requiere bloques `try/except` repetitivos.
- **Capa de Manejadores de Error (`src/web/handlers/error.py`)**: Es la **única responsable** de capturar las excepciones no controladas y de dominio, mapearlas al código HTTP apropiado y formatear la salida adecuada según el canal de la solicitud (JSON para API, HTML para Web).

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

El manejador centralizado traduce automáticamente cada tipo de excepción a su estado HTTP correspondiente según el **Enunciado §9**:

| Tipo de Excepción | Código HTTP | Significado en el Sistema | Estructura JSON (API) |
|---|:---:|---|---|
| `ValidationError` | `400 Bad Request` | Error en datos de entrada, formato o regla de negocio. | `{"error": {"code": "validation_error", "message": "...", "fields": {...}}}` |
| `PydanticValidationError` | `400 Bad Request` | Fallo de esquema o tipos en DTO de entrada. | `{"error": {"code": "validation_error", "message": "Datos de entrada inválidos.", "fields": {...}}}` |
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

4. **Dejar que el error handler haga su trabajo**:
   Los endpoints de la API no necesitan atrapar excepciones solo para convertirlas en JSON: el manejador global lo hace automáticamente.

5. **No agregar un logger en cada `except`**:
   El registro de respuestas 4xx y 5xx vive en un solo `after_request`, registrado en `create_app`. El detalle está en [LOGS.md](./LOGS.md).

