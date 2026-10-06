# Layout de la aplicación privada

Decisiones de la cáscara compartida (`layout.html`). No es el diseño final: es el molde que van a extender todos los módulos.

---

## Qué es el layout

En Jinja, `layout.html` es la plantilla base. Cada vista hace:

```jinja
{% extends 'layout.html' %}

{% block title %}Usuarios{% endblock %}

{% block content %}
    <!-- solo el contenido de esa pantalla -->
{% endblock %}
```

Header, menú, flashes y footer **no** se copian en cada página. Si un módulo redefine el chrome o arma su propio `<body>`, rompe la cáscara.

Bloques pensados para las vistas:


| Bloque    | Quién lo llena | Para qué                     |
| --------- | -------------- | ---------------------------- |
| `title`   | cada template  | Título de la pestaña         |
| `content` | cada template  | Contenido central del módulo |


---



## Estructura

1. **Barra superior:** marca, toggle claro/oscuro, usuario, atajos de cuenta.
2. **Nav lateral:** módulos de la app privada (en móvil pasa a una fila scrolleable).
3. **Área de trabajo:** flashes Bootstrap + `{% block content %}`.
4. **Footer** común.

---



## Bootstrap

- Versión fijada: **5.3.8**.
- Archivos locales (sin CDN):
  - `static/vendor/bootstrap-5.3.8/css/bootstrap.min.css`
  - `static/vendor/bootstrap-5.3.8/js/bootstrap.bundle.min.js`
- Orden en el layout: Bootstrap CSS → `styles.css` → (al final del body) bundle JS → `theme.js`.
- No usamos Tailwind. No mezclar frameworks CSS.
- Más adelante podríamos agregar source maps para debuggear con DevTools si lo llegamos a necesitar (bootstrap.min.css.map)

---



## Tema claro / oscuro (`data-theme`)

“Tokens de claro” = las variables CSS del tema claro (`--bg`, `--accent`, etc.). Están en `:root` / `[data-theme="light"]`, así la app **siempre** tiene paleta definida aunque nadie toque el toggle.

El oscuro es el otro set, activo solo con `data-theme="dark"` en `<html>`. También seteamos `data-bs-theme` para alinear componentes de Bootstrap 5.3.


| Token / uso      | Claro     | Oscuro    |
| ---------------- | --------- | --------- |
| fondo            | `#F4F3F5` | `#0F0B12` |
| superficie       | `#FFFFFF` | `#1A151F` |
| texto            | `#140F16` | `#F0EBF2` |
| muted            | `#5C5663` | `#A39BAA` |
| borde            | `#DDD8E0` | `#2E2835` |
| acento (primary) | `#37003C` | `#C4A0D8` |
| hover            | `#4D1A55` | `#D4B8E4` |
| on-accent        | `#FFFFFF` | `#0F0B12` |
| danger           | `#B42318` | `#F04438` |


Criterio: el violeta institucional es **acento**, no atmósfera completa. Fondos neutros fríos.

**Sidebar y footer:** no usan un bloque oscuro fijo. El sidebar comparte `--bg` con el área de trabajo; el ítem activo es una pastilla con `--accent`. El footer usa `--surface`, borde superior y texto centrado.

Persistencia: `localStorage` clave `admin-theme` (`light`  `dark`). Un script corto en el `<head>` aplica el tema antes del paint para evitar flash. El botón `#theme-toggle` está en la topbar.

---



## Tipografía (self-host)

Sin Google Fonts CDN. Archivos en `static/fonts/`:


| Uso             | Familia       | Archivos                                    |
| --------------- | ------------- | ------------------------------------------- |
| Marca / títulos | Outfit        | `fonts/outfit/*.woff2` (400/600/700)        |
| UI / cuerpo     | Source Sans 3 | `fonts/source-sans-3/*.woff2` (400/600/700) |


Solo subset latin. Se declaran con `@font-face` en `styles.css`.

---



## Navegación

Ítems del enunciado: Usuarios, Sectores, Personal, Tipos de menú, Ajustes. Más **Inicio** (`url_for('home')`).

Hoy con ruta real:

- **Inicio** → `url_for('home')`
- **Usuarios** → `url_for('users.index')` (activo si `request.endpoint` empieza con `users.`)

Los módulos que aún no existen van con `href="#"` y la clase `is-unavailable`.

Cuando nazca un módulo, en el mismo MR:

1. Cambiar ese ítem a `url_for('nombre_del_blueprint.endpoint')`.
2. Sacar `is-unavailable`.
3. Marcar activo con la clase Bootstrap `active` según `request.endpoint`.

**Paleta en componentes Bootstrap:** las clases compiladas (`.btn-primary`, `.page-link`, focus de inputs, badges semánticos) usan el azul/verde por defecto de Bootstrap aunque `--bs-primary` esté en `:root`. En `styles.css` se remapean a los tokens de esta página. No usar `text-bg-success` / `text-bg-info` (verde/cyan); para estados de usuario usar `badge-status-active`, `badge-status-blocked`, `badge-status-admin`.

---



## Sesión (hueco a propósito)

El layout lee `session.get('user_name')` si existe; si no, muestra “Sesión no iniciada”.

“Ver perfil” y “Cerrar sesión” todavía no tienen ruta. Después los implementamos en la feature de login.

No hardcodear un usuario de ejemplo en el HTML, no podemos hardcodear en esta materia.

---



## Mensajes flash

Canal común vía `flash()` de Flask + `alert` de Bootstrap.

```python
from flask import flash

flash("Usuario creado.", "success")
flash("El correo ya existe.", "error")  # se mapea a alert-danger
```

Categorías útiles: `success`, `info`, `warning`, `danger`. `error` se trata como `danger` en el template.
