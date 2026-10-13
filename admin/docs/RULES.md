# Reglas del equipo — Proyecto de Software 2026

Convenciones para trabajar en grupo en la **Etapa 1** (aplicación privada Flask + Jinja, modelo de datos, API).

> Si agregamos una regla nueva (de clase, práctica o decisión del grupo), la anotamos acá en la sección que corresponda.  
> El lenguaje del **negocio** (roles, pedidos, cupos, etc.) vive en `[DOMAIN.md](./DOMAIN.md)`.

---

## 📌 Reglas de Merge Request: Uso de "Delete source branch"

Al aceptar un Merge Request (MR) en GitLab, siempre van a ver una casilla de verificación antes de confirmar:

[] Delete source branch when merge request is accepted

Esta opción elimina del servidor (GitLab) la rama desde la cual estás enviando los cambios (la rama de origen) una vez que se completa el merge. Para evitar problemas y mantener el repositorio ordenado, sigamos estas reglas según el caso:

#### 🟢 Cuándo DEJAR TILDADA la opción (Recomendado para Features)

Cuando estés integrando una rama de trabajo temporal (por ejemplo, feature/login, fix/errores-css) hacia development.

Por qué: una vez que la funcionalidad o arreglo ya está en development, la rama de origen ya cumplió su propósito. Borrarla ayuda a mantener el repositorio limpio y evita acumular decenas de ramas sin uso.

#### 🔴 Cuándo DESTILDAR la opción (Ramas Permanentes)

Cuando estés haciendo merge desde una rama de uso continuo que no debe desaparecer.

Ejemplo principal: Cuando hagamos merge de development hacia main.

Por qué: development es nuestra rama base de trabajo diario. Si dejamos la opción tildada, GitLab la borrará y bloquearemos el trabajo de todo el equipo hasta que alguien la restaure manualmente.

Otro caso: Si estás adelantando código de una feature a development pero todavía te falta trabajo y vas a seguir usando esa misma rama.

En resumen: Borramos las ramas "descartables" de feature cuando terminamos, pero protegemos manualmente las ramas estructurales como development destildando la opción.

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
| SQLAlchemy                  | versión **fijada** en Poetry                          | Único acceso a BD (anti SQL injection)                                     |
| Flask-Session               | versión **fijada** en Poetry                          | Sesiones en servidor                                                       |
| Hash de contraseñas         | bcrypt                                                | Versión fijada en Poetry                                                   |
| Frontend Etapa 2            | Vue.js **3** + `package.json` con versiones definidas | Fuera de alcance de Etapa 1                                                |
| CSS                         | **Bootstrap 5.3.8** (vendor local)                    | Un solo framework como recomendó el profe. Ver `[LAYOUT.md](./LAYOUT.md)`. |


Reglas de dependencias:

- Toda librería Python va en `pyproject.toml` / `poetry.lock` con versión definida.
- En Etapa 2, lo mismo con `package.json` / lockfile.
- Antes de sumar una lib “conveniente”, que todos podamos explicar qué hace; si hay duda, consultar al profe.
- **Prohibido** abstraer el login completo (p. ej. Flask-Login).
- **CSS:** usamos **Bootstrap 5.3.8** vendoreado en `admin/static/vendor/bootstrap-5.3.8/` (sin CDN). No mezclar con Tailwind. Con respecto a la paleta de colores, tipografías self-host y `data-theme`: `[LAYOUT.md](./LAYOUT.md)`.



### Docker

No es requisito de la cátedra. Vamos a utilizar Docker **solo para PostgreSQL 16** (`docker compose`), y correr Flask + Poetry en la máquina local.

- **A favor (solo Postgres):** mismo motor/versión para todos, setup rápido, menos “en mi PC anda”. Más adelante sí lo implementamos, por ahora no.
- **Flask dentro de Docker:** complica el día a día (debug, hot-reload, Poetry) sin beneficio claro en Etapa 1.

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
| **Validador (DTO)** | `src/core/validators/`       | **Forma** del envío (Pydantic): tipos, largos, formato, contraseñas iguales. Sin BD ni Flask. Códigos en inglés.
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



### Atención con los nombres (teoría)

- Flask llama **view function** a la función asociada a una ruta.
- En el mapa MVC de la materia, esa función es principalmente el **controlador**.
- Jinja produce la presentación: eso es la **vista**.
- **No confundir el nombre de la API del framework con la responsabilidad del código.**



### Criterio mental (sin sumar capas extra)

No adoptamos Clean Architecture formal. Como chequeo rápido al ubicar una regla de negocio:

> ¿Puedo probar esta regla sin levantar Flask ni la base de datos?

Si la respuesta es sí, la regla está bien separada del framework. Lectura opcional: [Clean Architecture — Santiago Roldán](https://medium.com/@_sroldan/clean-architecture-la-forma-de-crear-c%C3%B3digo-limpio-testable-y-escalable-9af26ccf2028).

Estructura de referencia del proyecto:

```text
admin/
├── src/
│   ├── __init__.py
│   ├── core/                      # Dominio, reglas y persistencia
│   │   ├── exceptions/            # Excepciones de dominio tipadas por módulo
│   │   ├── models/                # Tablas SQLAlchemy (sin lógica de consulta)
│   │   ├── validators/            # DTOs Pydantic (capa 1)
│   │   ├── services/              # Negocio y orquestación (capa 2)
│   │   ├── repositories/          # Acceso a datos y consultas SQL
│   │   ├── database.py            # Instancia db de SQLAlchemy
│   │   └── security.py            # Hash y verificación Argon2id
│   └── web/                       # Capa web y controladores
│       ├── __init__.py            # Application Factory: create_app()
│       ├── api/                   # Controladores REST API (JSON + JWT)
│       ├── controllers/           # Controladores Web (HTML Jinja + Session)
│       ├── handlers/              # Manejo centralizado de errores (register_error_handlers)
│       ├── helpers/               # form_errors, http (wants_json), jinja_filters (hora_ar)
│       ├── templates/             # Plantillas Jinja2
│       └── static/                # CSS, JS, imágenes
└── pyproject.toml
```

- Usar **Application Factory** (`create_app`) y **Blueprints** por módulo (tanto para web como para `/api`).
- **Manejo de errores centralizado:** Los servicios lanzan excepciones de dominio (`src/core/exceptions/`). Los controladores no atrapan excepciones genéricas; `src/web/handlers/error.py` captura los errores de dominio y responde según el canal (JSON en `/api/*` y HTML con flashes en la web privada). Ver detalle completo en `[EXCEPCIONES_Y_MANEJO_DE_ERRORES.md](./EXCEPCIONES_Y_MANEJO_DE_ERRORES.md)`.
- **Cruce entre dominios:** Cada servicio habla únicamente con **su** repositorio. Si se requiere acceder a datos o lógica de otro dominio, se inyecta/utiliza el **Servicio** correspondiente, **nunca su repositorio**.
- **Imports:** Siempre al inicio del archivo (PEP 8). Prohibido importar módulos dentro de funciones o usar imports diferidos.
- Templates heredan de un `layout.html` con `{% extends %}` / `{% block %}`.
- Decisiones de la cáscara (nav, flashes, bloques): `[LAYOUT.md](./LAYOUT.md)`.
- Enlaces con `url_for('blueprint.endpoint')`, no rutas hardcodeadas al disco.



### Escape de datos en templates (Jinja)

```html
<p>{{ observacion }}</p>
```

- En templates HTML de Flask, Jinja **escapa solo** los valores (`<`, `>`, etc.).
- **No** usar `|safe` en contenido aportado por usuarios para “arreglar cómo se ve”.
- El escape **no reemplaza** permisos, CSRF ni otras defensas.

---



## 3. Estilo de código Python

Seguimos **PEP 8** como base. Podemos aplicar docstrings en el código.


| Tema                  | Convención                                                                          |
| --------------------- | ----------------------------------------------------------------------------------- |
| Indentación           | **4 espacios** en todos los archivos (Python, HTML, CSS, JS, etc.). Ver nota abajo. |
| Longitud de línea     | Preferir ≤ 88–100 caracteres                                                        |
| Archivos / módulos    | `snake_case.py`                                                                     |
| Funciones y variables | `snake_case`                                                                        |
| Clases                | `PascalCase`                                                                        |
| Constantes            | `UPPER_SNAKE_CASE`                                                                  |
| Privado “interno”     | prefijo `_nombre`                                                                   |
| Strings               | comillas consistentes en el archivo; preferir `"` salvo que sea más legible `'`     |
| Imports               | Siempre arriba de todo (PEP 8). Orden: estándar → terceros → locales; ordenados; evitar `*`. Nunca importar adentro de funciones. |
| Type hints            | Recomendados en funciones públicas de `core` y firmas de API                        |




### Indentación: Tab en el teclado

**Se debe utilizar la tecla Tab.**


| Forma de trabajar                                          | ¿OK?                                                                             |
| ---------------------------------------------------------- | -------------------------------------------------------------------------------- |
| Apretás **Tab** y el editor inserta espacios (“soft tabs”) | ✅ Así hay que trabajar                                                           |
| Apretás Space varias veces                                 | ✅ Válido, pero más incómodo y propenso a errores VALEEEEEEEEEEEENNNNNN!!!!!!! xd |


La regla del equipo está en el `.editorconfig` de la raíz del repo (`code/`):

- **Todos los archivos:** `indent_style = space` e `indent_size = 4` (Python, HTML, CSS, JS, templates, etc.)

**Obligatorio en Cursor / VS Code:** instalar la extensión **EditorConfig**. Sin esa extensión el archivo no se aplica solo.

No usamos `.vscode/settings.json` para esto: alcanza con EditorConfig y las reglas funcionan aunque alguien abra `admin/` o `code/` como carpeta de trabajo.

### Nombres en código vs. UI

- **Código, rutas, blueprints, permisos, tablas, columnas, JSON de API:** inglés o identificadores técnicos en minúsculas (`snake_case` / `kebab` en URLs si aplica).
- **Textos visibles al usuario (templates, mensajes flash, errores de formulario):** español.
- **Commits:** ver sección 5.
- **Comentarios y docstrings:** español, breves, solo cuando aportan contexto.

Permisos (requisito del enunciado): patrón `modulo_accion`, ej. `user_index`, `user_new`, `user_update`.

---



## 4. Organización de ramas (Git / GitLab)

- Rama principal (estable): `main` 
- Rama de desarrollo: `development`
- Trabajo diario en ramas cortas: `feat/…`, `fix/…`, `docs/…`, `chore/…`.
- Un Merge Request por cambio revisable; evitar commits gigantes “de todo el módulo”.
- No pushear secretos (`.env`, contraseñas, dumps con datos reales).

---



## 5. Mensajes de commit — Conventional Commits

Especificación: [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/).

### Formato

```text
<type obligatorio en ingles>[alcance opcional en ingles]: <descripción obligatoria en español>

[cuerpo opcional en español]

[footer opcional en español]
```



### Regla del grupo


| Parte                                    | Idioma      | Ejemplo                                |
| ---------------------------------------- | ----------- | -------------------------------------- |
| `type` (y `scope/alcance` si hay)        | **inglés**  | `feat`, `fix`, `docs`                  |
| Descripción, cuerpo y footers narrativos | **español** | `agregar listado paginado de usuarios` |




### Types que usamos


| Type       | Cuándo                                                                         |
| ---------- | ------------------------------------------------------------------------------ |
| `feat`     | Nueva funcionalidad                                                            |
| `fix`      | Corrección de bug                                                              |
| `docs`     | Solo documentación                                                             |
| `style`    | Formato (sin cambio de lógica)                                                 |
| `refactor` | Cambio interno sin feat/fix. La funcionalidad se mantiene pero se refactorizó. |
| `test`     | Tests                                                                          |
| `chore`    | Mantenimiento (deps, config, ignore)                                           |
| `ci`       | Pipeline / CI                                                                  |
| `perf`     | Mejoras de rendimiento                                                         |


Breaking change: `!` después del type/scope, o footer `BREAKING CHANGE: …`.

### Ejemplos correctos

```text
feat(users): agregar CRUD de usuarios para el administrador

fix(auth): impedir login de usuarios bloqueados

docs: aclarar convención MVC de view function vs controlador

chore(poetry): agregar dependencia Flask-Session
```



### Ejemplos incorrectos

```text
feat: Add user CRUD          # descripción en inglés
Added users module           # sin type
FEAT(users): algo            # type en mayúsculas (evitar)
```

---



## 6. API HTTP JSON (Etapa 1)

Usaremos una **API HTTP JSON orientada a recursos**; eso solo **no demuestra REST completo**.

REST es un **estilo arquitectónico** (no «CRUD con JSON»). Incluye, entre otras restricciones: cliente–servidor, solicitudes **sin estado de sesión** en el servidor, caché, capas e **interfaz uniforme**. La interfaz uniforme abarca recursos, representaciones, mensajes autodescriptivos e **hipermedia**.

En la práctica de la materia:

- Diseñamos contrato JSON por **recursos** (URL + método HTTP), no por “funciones” del servidor.
- JSON es una **representación**; el objeto ORM no cruza la red.
- No pretendemos HATEOAS / hipermedia completa: somos conscientes de que no es “REST al 100 %”.

### Errores HTTP (contrato de la API)

Usamos los códigos del enunciado de forma coherente:

- **400** — datos inválidos (JSON mal formado, validación Pydantic, filtros/query incorrectos).
- **401** — falta de autenticación o token inválido/expirado.
- **403** — autenticado pero sin permisos para la operación.
- **404** — recurso inexistente.
- **409** — conflicto con el estado actual (duplicados, estado incompatible, etc.).

No usamos **422** en este proyecto: la validación de entrada de la API responde **400**.

---



## 7. Reglas de producto que afectan el código (Etapa 1)

Resumen operativo; el glosario completo está en `DOMAIN.md`.

1. Validar en **cliente y servidor**; el servidor es la fuente de verdad.
2. Contraseñas: hash seguro; nunca en listados, logs ni respuestas de API.
3. Soft-delete / desactivar cuando haya historial (usuarios, sectores, personal); no borrar si hay operaciones asociadas.
4. Listados: paginación en servidor (máx. 25 por página, o el valor de configuración del sistema).
5. Login de la app privada: obligatorio; sin Flask-Login.
6. Roles y permisos pueden sembrarse por migración/seed; no hace falta UI de ABM de permisos en esta etapa.
7. **Usuario** ≠ **Personal** (ver dominio): no mezclar tablas ni conceptos.

---



## 8. Cómo sumar reglas nuevas

Cuando salga algo en una clase de teoría/práctica:

1. Anotar en la sección correcta de este archivo (o en `DOMAIN.md` si es del negocio).
2. Incluir un ejemplo ✅ / ❌ si evita confusiones.
3. Avisar al grupo en el canal del equipo.

