# JWT de la API

El access token de `/api/*` es un JWT propio. La app privada no lo usa: esa sesión es la cookie de Flask-Session.

## Qué lleva el token

Lo arma `create_access_token` en `src/web/helpers/jwt_auth.py`.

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

Después `get_current_api_user` busca un usuario activo. Si está bloqueado o no existe, 401. Si `ver` no es igual a `token_version`, 401 con código `token_revoked`, aunque a `exp` le falten horas.

## Cómo se revoca

`token_version` es un entero en `users` (default 0). El logout de la API (`POST /api/auth/logout`) y un cambio de clave en `UserService.update` lo incrementan y lo guardan.

El próximo login copia el número nuevo. Los token emitidos antes dejan de coincidir.

Las 8 horas siguen siendo el vencimiento de un token que nadie invalidó. La versión lo corta antes. Sin `exp`, un token que nunca se revoca no caducaría.

En una base que ya existía, `create_all` no agrega la columna. `create_tables` ejecuta el `ALTER TABLE` si falta (`src/core/database.py`).

## Opción descartada

Access token de minutos más un refresh token guardado en una tabla, que el logout borra. El front tendría que renovar el access al vencer, y el access ya emitido seguiría válido esos minutos. Para retirar el token en el acto, en el logout y al cambiar la clave, alcanza la columna en el usuario.
