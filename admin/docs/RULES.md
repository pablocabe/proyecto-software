# Reglas del equipo — Proyecto de Software 2026

Convenciones para trabajar en grupo en la **Etapa 1** (aplicación privada Flask + Jinja, modelo de datos, API).

> Si agregamos una regla nueva (de clase, práctica o decisión del grupo), la anotamos acá en la sección que corresponda.  
> El lenguaje del **negocio** (roles, pedidos, cupos, etc.) vive en [DOMAIN.md](./DOMAIN.md).

---

## Merge Request: "Delete source branch"

Al mergear, tildar **Delete source branch** en `feat/…` y `fix/…` hacia `development`. Destildarla al mergear `development` hacia `main`, o si la rama se sigue usando.

---



## 1. Stack y versiones (Etapa 1)

Versiones del **servidor de la cátedra** (entrega se evalúa ahí). Desarrollar alineado a esto:


| Componente                  | Versión exigida / de referencia                       | Notas                                                                      |
| --------------------------- | ----------------------------------------------------- | -------------------------------------------------------------------------- |
| Python                      | **3.14.4**                                            | Fijar en `pyproject.toml` (`python = "3.14.4"` o `~3.14.4`)                |
| Poetry                      | **2.4.1**                                             | Gestión obligatoria de deps; no `pip install` suelto en el repo            |
| PostgreSQL                  | **16**                                                | Misma major que el servidor                                                |
| Servidor web (prod cátedra) | **nginx 1.28.3** (Ubuntu)                             | Solo despliegue de cátedra; en local no hace falta nginx                   |
| Flask                       | versión **fijada** en Poetry                          | Framework de la app privada + API                                          |
| Jinja2                      | la que traiga / fije el proyecto con Flask            | Motor de plantillas obligatorio (app privada)                              |
| flask-sqlalchemy-lite       | versión **fijada** en Poetry                          | Acceso a BD. SQLAlchemy entra por esta librería, no como dependencia directa |
| Flask-Session               | versión **fijada** en Poetry                          | Sesiones en servidor                                                       |
| Hash de contraseñas         | bcrypt                                                | Versión fijada en Poetry                                                   |
| Frontend Etapa 2            | Vue.js **3** + `package.json` con versiones definidas | Fuera de alcance de Etapa 1.                                               |
| Node.js                     | **^24.12.0**                                          | Línea 24, desde 24.12.0. Va en `portal/package.json`, `.nvmrc` y `.npmrc`. |
| CSS                         | **Bootstrap 5.3.8** (vendor local)                    | Un solo framework como recomendó el profe. Ver [LAYOUT.md](./LAYOUT.md).   |


Reglas de dependencias:

- Toda librería Python va en `pyproject.toml` / `poetry.lock` con versión definida.
- En Etapa 2, lo mismo con `package.json` / lockfile.
- Antes de sumar una lib “conveniente”, que todos podamos explicar qué hace; si hay duda, consultar al profe.
- **Prohibido** abstraer el login completo (p. ej. Flask-Login).
- **CSS:** usamos **Bootstrap 5.3.8** vendoreado en `admin/static/vendor/bootstrap-5.3.8/` (sin CDN). No mezclar con Tailwind. Con respecto a la paleta de colores, tipografías self-host y `data-theme`: [LAYOUT.md](./LAYOUT.md).



### Docker

No es requisito de la cátedra. Vamos a utilizar Docker **solo para PostgreSQL 16** (`docker compose`), y correr Flask + Poetry en la máquina local.

Comando de desarrollo de referencia (clase MVC):

```bash
poetry run flask --app web:create_app run --debug
```

`--debug` solo en desarrollo. Secretos y claves fuera del código (variables de entorno / config local no versionada).

---



## 2. Arquitectura MVC (mapa de la cátedra)

Flask **no** impone MVC; lo usamos para separar responsabilidades.


| Responsabilidad     | Dónde vive                   | Qué hace / qué no hace                                                                                                                                             |
| ------------------- | ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Controlador**     | `src/web/controllers/`       | Interpreta HTTP. Lee `request`, arma el DTO, delega al **Servicio** y elige template/redirect. Traduce errores a español (`web/helpers/`). No toca BD ni repos.    |
| **Validador (DTO)** | `src/core/validators/`       | **Forma** del envío (Pydantic): tipos, largos, formato, contraseñas iguales. Sin BD ni Flask. Códigos en inglés. |
| **Servicio**        | `src/core/services/`         | **Lógica de negocio** (reglas de `DOMAIN.md`): unicidad, FKs, hash, orquestación. Habla con **su** repo; otro dominio → **otro servicio**. Sin Flask/HTTP/español. |
| **Repositorio**     | `src/core/repositories/`     | **Único** lugar que usa SQLAlchemy (`db.session`). Hace las consultas. No toma decisiones de negocio.                                                              |
| **Modelos (BD)**    | `src/core/models/`           | Definición de las tablas. Solo guardan datos, no deben tener funciones que consulten a la base.                                                                    |
| **Vista**           | `src/web/templates/` (Jinja) | Presenta datos. No ejecuta SQL ni decide permisos de negocio.                                                                                                      |




### Flujo de interacción obligatorio

Para que el código escale a la Etapa 2 sin romper nada, el camino de los datos debe ser **siempre** unidireccional:

1. El **Controlador** recibe el POST y arma el **DTO** (capa 1). Si falla `ValidationError`, traduce y re-renderiza el form.
2. El **Servicio** aplica reglas de negocio / referencias (capa 2). Si falla, lanza error tipado con códigos en inglés.
3. Si todo cierra, el servicio llama a **su** **Repositorio** para persistir.
4. El **Controlador** atrapa el resultado (flash + redirect, o errores de capa 2 traducidos al form).

Capa 1 = solo este envío (DTO). Capa 2 = lo que necesita leer la base (en el servicio, no en el DTO).

#### Cruce entre dominios

- Cada servicio habla solo con **su** repositorio.
- Si una regla necesita otro dominio (rol, sector, pedidos), el servicio llama al **servicio** de ese dominio, no a su repositorio.
- El controlador nunca habla con repositorios.

Ejemplo (módulo usuarios):

```text
UsersController → UserCreateDTO → UserService → UserRepository
                                      ↓
                                 RoleService → RoleRepository
                                 SectorService → SectorRepository
```

Estructura de referencia del proyecto:

```text
admin/
├── src/
│   ├── core/                      # Dominio, reglas y persistencia
│   │   ├── constants/             # Nombres de rol, tipos de menú y personal, autorizaciones
│   │   ├── exceptions/            # Excepciones de dominio tipadas por módulo
│   │   ├── models/                # Tablas SQLAlchemy (sin lógica de consulta)
│   │   ├── validators/            # DTOs Pydantic (capa 1)
│   │   ├── services/              # Negocio y orquestación (capa 2)
│   │   ├── repositories/          # Acceso a datos y consultas SQL
│   │   ├── utils/                 # Hashing (bcrypt), fechas, CSV
│   │   ├── database.py            # Instancia db de SQLAlchemy
│   │   └── seeds.py               # Seeds de datos iniciales
│   └── web/                       # Capa web y controladores
│       ├── __init__.py            # Application Factory: create_app()
│       ├── api/                   # Controladores REST API (JSON + JWT)
│       ├── controllers/           # Controladores Web (HTML Jinja + Session)
│       ├── handlers/              # Manejo centralizado de errores (register_error_handlers)
│       ├── helpers/               # auth, form_errors, http (wants_json), jinja_filters, jwt_auth
│       ├── validators/            # DTOs Pydantic de la capa web (solicitudes)
│       ├── templates/             # Plantillas Jinja2
│       ├── config.py              # Configuración por entorno
│       └── logging_config.py      # Logger de la app
├── static/                        # CSS, JS, fuentes y Bootstrap vendoreado
└── pyproject.toml
```

- Usar **Application Factory** (`create_app`) y **Blueprints** por módulo (tanto para web como para `/api`).
- Errores, códigos HTTP y el JSON de los modales: [EXCEPCIONES_Y_MANEJO_DE_ERRORES.md](./EXCEPCIONES_Y_MANEJO_DE_ERRORES.md).
- Cáscara y herencia de templates: [LAYOUT.md](./LAYOUT.md).
- Enlaces con `url_for('blueprint.endpoint')`, no rutas hardcodeadas al disco.
- No usar `|safe` con datos del usuario. El proyecto no usa token CSRF.

---



## 3. Estilo de código

### Python

Seguimos **PEP 8** como base. Podemos aplicar docstrings en el código.


| Tema                  | Convención                                                                          |
| --------------------- | ----------------------------------------------------------------------------------- |
| Indentación           | **4 espacios** (`.editorconfig` en la raíz). Instalar la extensión EditorConfig.    |
| Longitud de línea     | Preferir ≤ 88–100 caracteres                                                        |
| Archivos / módulos    | `snake_case.py`                                                                     |
| Funciones y variables | `snake_case`                                                                        |
| Clases                | `PascalCase`                                                                        |
| Constantes            | `UPPER_SNAKE_CASE`                                                                  |
| Privado “interno”     | prefijo `_nombre`                                                                   |
| Strings               | comillas consistentes en el archivo; preferir `"` salvo que sea más legible `'`     |
| Imports               | Siempre arriba de todo (PEP 8). Orden: estándar → terceros → locales; ordenados; evitar `*`. |
| Type hints            | Recomendados en funciones públicas de `core` y firmas de API                        |




### Nombres en código vs. UI

- **Código, rutas, blueprints, permisos, tablas, columnas, JSON de API:** inglés o identificadores técnicos en minúsculas (`snake_case` / `kebab` en URLs si aplica).
- **Textos visibles al usuario (templates, mensajes flash, errores de formulario):** español.
- **Commits:** ver sección 5.
- **Comentarios y docstrings:** español, breves, solo cuando aportan contexto.

Permisos (requisito del enunciado): patrón `modulo_accion`, ej. `user_index`, `user_new`, `user_update`.

### JavaScript

Guía de estilo: [Google JavaScript Style Guide](https://google.github.io/styleguide/jsguide.html) (la clase 7 exige elegir un estilo). Vale para `admin/static/js/` y para el frontend Vue 3 de la etapa 2.

| Tema | Convención |
| --- | --- |
| Indentación | 2 espacios |
| Punto y coma | siempre |
| Strings | comillas simples. Si el texto lleva una variable, template literal |
| Variables | `const`. `let` solo si el valor cambia. Prohibido `var` |
| Igualdad | `===` y `!==` |
| Funciones | flecha en callbacks y funciones cortas |
| Componentes Vue | Composition API, con `<script setup>`. Una sola forma en todo `portal/`. |
| Token del portal | `sessionStorage`. No `localStorage`. Definido en clase. |

En Cursor o VS Code hace falta la extensión [Vue (Official)](https://marketplace.visualstudio.com/items?itemName=Vue.volar). Sin ella el editor no entiende los archivos `.vue`.

En el navegador, la clase 9 pide [Vue DevTools](https://devtools.vuejs.org/): [Chrome, Edge o Brave](https://chromewebstore.google.com/detail/vuejs-devtools/nhdogjmejiglipccpnnnanhbledajbpd) y [Firefox](https://addons.mozilla.org/en-US/firefox/addon/vue-js-devtools/). En las herramientas del navegador, activar el formateador de objetos propio.

`.editorconfig` aplica 2 espacios a `*.js`, `*.mjs`, `*.cjs` y `*.vue`. Python y el resto del repositorio siguen en 4 espacios. Las comillas las aplica Prettier.

ESLint y Prettier viven en `portal/`, no en `admin/`.

Desde `portal/`, cada vez que se cambia `src/` y antes de commitear:

```bash
npx prettier --write src/
npx eslint src/
```

Prettier reescribe `src/`: espacios, comillas y punto y coma, según `portal/.prettierrc.json` (estilo Google). ESLint revisa errores y malas prácticas (`var`, `==`, variables sin usar) y no formatea. Ninguno de los dos mira `admin/static/js/`.

Node del frontend: `^24.12.0`, fijado en `portal/package.json`.

El access token del portal se guarda en `sessionStorage`. Sigue disponible si se recarga la pestaña y desaparece al cerrarla. No se imprime en la URL, en pantalla ni en la consola.

---



## 4. Organización de ramas (Git / GitLab)

- Rama principal (estable): `main` 
- Rama de desarrollo: `development`
- Trabajo diario en ramas cortas: `feat/…`, `fix/…`, `docs/…`, `chore/…`.
- Un Merge Request por cambio revisable; evitar commits gigantes “de todo el módulo”.
- No pushear secretos (`.env`, contraseñas, dumps con datos reales).

---



## 5. Mensajes de commit — Conventional Commits

[Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/): `<type en inglés>(alcance opcional): descripción en español`.

### Types que usamos


| Type       | Cuándo                                                                          |
| ---------- | ------------------------------------------------------------------------------- |
| `feat`     | Nueva funcionalidad                                                             |
| `fix`      | Corrección de bug                                                               |
| `docs`     | Solo documentación                                                              |
| `style`    | Formato (sin cambio de lógica)                                                  |
| `refactor` | Cambio interno sin feat/fix. La funcionalidad se mantiene pero se refactorizó.  |
| `test`     | Tests                                                                           |
| `chore`    | Mantenimiento (deps, config, ignore)                                            |
| `ci`       | Pipeline / CI                                                                   |
| `perf`     | Mejoras de rendimiento                                                          |


```text
feat(users): agregar CRUD de usuarios para el administrador   # bien
feat: Add user CRUD                                           # mal: descripción en inglés
```

---



## 6. API HTTP JSON (Etapa 1)

Usaremos una **API HTTP JSON orientada a recursos**; eso solo **no demuestra REST completo**.

REST es un **estilo arquitectónico** (no «CRUD con JSON»). Incluye, entre otras restricciones: cliente–servidor, solicitudes **sin estado de sesión** en el servidor, caché, capas e **interfaz uniforme**. La interfaz uniforme abarca recursos, representaciones, mensajes autodescriptivos e **hipermedia**.

En la práctica de la materia:

- Diseñamos contrato JSON por **recursos** (URL + método HTTP), no por “funciones” del servidor.
- JSON es una **representación**; el objeto ORM no cruza la red.
- No pretendemos HATEOAS / hipermedia completa: somos conscientes de que no es “REST al 100 %”.

Códigos HTTP de `/api/*` y el JSON de los modales: [EXCEPCIONES_Y_MANEJO_DE_ERRORES.md](./EXCEPCIONES_Y_MANEJO_DE_ERRORES.md).

---



## 7. Reglas de producto que afectan el código (Etapa 1)

Resumen operativo; el glosario completo está en `DOMAIN.md`.

1. Validar en **cliente y servidor**; el servidor es la fuente de verdad.
2. Contraseñas: hash seguro; nunca en listados, logs ni respuestas de API.
3. Soft-delete / desactivar cuando haya historial (usuarios, sectores, personal); no borrar si hay operaciones asociadas.
4. Listados: paginación en servidor (máx. 25 por página, o el valor de configuración del sistema).
5. Login de la app privada: obligatorio.
6. Roles y permisos pueden sembrarse por migración/seed; no hace falta UI de ABM de permisos en esta etapa.
7. **Usuario** ≠ **Personal** (ver dominio): no mezclar tablas ni conceptos.
