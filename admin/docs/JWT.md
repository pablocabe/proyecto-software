# JWT de la API

El access token de `/api/*` es un JWT propio. La app privada no lo usa: esa sesión es la cookie de Flask-Session.

## Qué lleva el token

Lo arma `create_access_token` en `src/web/helpers/jwt_auth.py`. El login con email/contraseña y el login con Google (`POST /api/auth/google`) llaman a la misma función y emiten el mismo tipo de Bearer.

| Claim | Valor |
|---|---|
| `iss` | `ludovica-admin` (`JWT_ISSUER` en `src/web/config.py`) |
| `aud` | `ludovica-api` (`JWT_AUDIENCE`) |
| `sub` | id del usuario |
| `ver` | `users.token_version` en el momento del login |
| `iat` / `exp` | emisión y vencimiento, en UTC. Vive 8 horas (`JWT_ACCESS_TOKEN_EXPIRES`) |

El email no va en el payload: está firmado, no cifrado, y para entrar alcanza `sub`. El login y `GET /api/auth/me` lo devuelven en el JSON de la respuesta, leído de la base.

## Cómo se acepta

`decode_access_token` exige firma HS256, `iss`, `aud`, `exp` y `ver`. Un token de otra audiencia no pasa aunque comparta la clave.

Después `get_current_api_user` consulta la base en **cada request**:

1. Busca un usuario activo (`AuthService.get_active_user`). Si no existe o está bloqueado (`is_active=false`), 401.
2. Compara el claim `ver` con `users.token_version`. Si no coinciden, 401 con código `token_revoked`, aunque a `exp` le falten horas.

Los permisos del rol tampoco viajan en el JWT: se releen del catálogo en cada request (`api_permission_required`).

## Cómo se revoca

`token_version` es un entero en `users` (default 0). Lo incrementan y lo guardan:

- el logout de la API (`POST /api/auth/logout`);
- un cambio de clave en `UserService.update`;
- un cambio de rol en `UserService.update`;
- la desactivación del usuario (`toggle_active`, baja por historial en `destroy`, o `is_active=false` en `update`).

Así un JWT emitido antes de la baja o del cambio de rol no vuelve a servir (tampoco si más adelante se reactiva la cuenta).

**Logout y sesiones concurrentes:** subir `token_version` invalida **todos** los Bearer emitidos para ese usuario, no solo el de la pestaña que cerró sesión. Si el mismo usuario tenía el portal abierto en otra tablet o navegador, esas sesiones también dejan de autenticarse hasta un login nuevo.

El próximo login emite un JWT nuevo con el `token_version` actual. Los emitidos antes quedan con un `ver` viejo y se rechazan.

Las 8 horas siguen siendo el vencimiento de un token que nadie invalidó. La versión lo corta antes. Sin `exp`, un token que nunca se revoca no caducaría.

La columna `users.token_version` está en el modelo (`User`) y ya forma parte del esquema en uso.

## Dónde lo guarda el portal

Con 8 horas de vida, el lugar de almacenamiento importa: quien tenga el Bearer es el usuario hasta que expire o se revoque.

El portal lo guarda en **`sessionStorage`** (`portal_access_token`, vía `../../portal/src/services/api.js` — paquete `portal` del monorepo, no de este repo):

- Sobrevive al F5 de la misma pestaña (turno de comedor / uso continuo en tablet).
- Se borra al cerrar la pestaña (mejor que `localStorage` en una PC o tablet compartida).
- Es accesible desde JavaScript: hay que cuidar XSS (mismo riesgo que cualquier token en header `Authorization`).
- No va en la URL, ni en pantalla, ni en el estado de Pinia.

Cerrar la pestaña **no** revoca el token en el servidor: solo borra la copia local. La revocación en API es por `token_version` o por `exp`.

La duración de 8 horas responde al enunciado (sesión abierta durante un turno de Sector Comedor). Elegimos ese margen para no pedir login a mitad del servicio en el kiosco.
