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
| positive         | `#0F766E` | `#5EB3A8` |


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

Ítems del menú: Inicio, Usuarios, Sectores, Personal y Ajustes. Cada uno se muestra si la sesión tiene el permiso de listado correspondiente. Tipos de menú no tiene ABM: el catálogo se precarga por seed y se consulta por API.

Hoy con ruta real:

- **Inicio** → `url_for('home')`
- **Usuarios** → `url_for('users.index')` (activo si `request.endpoint` empieza con `users.`)
- **Sectores** → `url_for('sectors.index')`
- **Personal** → `url_for('personnel.index')`
- **Ajustes** → `url_for('settings.edit')`

Al agregar un módulo, el ítem usa `url_for` del blueprint y la clase Bootstrap `active` según `request.endpoint`.

**Paleta en componentes Bootstrap:** las clases compiladas (`.btn-primary`, `.page-link`, focus de inputs, badges semánticos) usan el azul/verde por defecto de Bootstrap aunque `--bs-primary` esté en `:root`. En `styles.css` se remapean a los tokens de esta página.

### Clases permitidas / prohibidas (módulos)

Usar siempre tokens o clases ya remapeadas. Objetivo: mismo look en claro y oscuro, sin verde/amarillo/cyan de Bootstrap.


| Uso                                       | Usar                                                                                                                                          | No usar                                                                                          |
| ----------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| CTA principal (Nuevo, Guardar, Confirmar) | `btn-primary`                                                                                                                                 | `btn-success`, `btn-info`                                                                        |
| Filtrar / Cancelar / Volver               | `btn-outline-primary` (filtrar) / `btn-outline-secondary` (cancelar, volver)                                                                  | `btn-warning`, `btn-secondary` “de fábrica” sin remap                                            |
| Acciones de fila en listados              | **Ver** `btn-outline-secondary` · **Editar** `btn-outline-primary` · **Activar** `btn-outline-positive` · **Desactivar** `btn-outline-danger` | Invertir Ver/Editar; `btn-outline-primary` en Activar; omitir Eliminar en un módulo y no en otro |
| Destructiva (fuera de fila)               | `btn-outline-danger` o `btn-danger`                                                                                                           | —                                                                                                |
| Activar / restaurar                       | `btn-outline-positive`                                                                                                                        | `btn-outline-success`, `btn-success`                                                             |
| Estado activo / inactivo                  | `badge-status-active`, `badge-status-blocked`                                                                                                 | `bg-success`, `bg-secondary`, `text-bg-success`                                                  |
| Pedido / autorización                     | `badge-status-confirmed`, `badge-status-authorized`, `badge-status-rejected`, `badge-status-review`, `badge-status-pending`                   | `bg-warning text-dark`, `bg-light`, `bg-dark`                                                    |
| Regular / Excepción                       | `badge-status-regular`, `badge-status-exception`                                                                                              | `bg-warning`, `bg-info`                                                                          |
| Tipo de comida / menú                     | `badge-meal`, `badge-neutral`                                                                                                                 | un color Bootstrap distinto por comida                                                           |
| Rol (ej. Jefe)                            | `badge-role`                                                                                                                                  | `bg-info text-dark`                                                                              |
| Íconos de acento                          | `icon-accent` o `text-primary`                                                                                                                | `text-success`, `text-warning`, `text-info`                                                      |
| Contraste forzado                         | —                                                                                                                                             | `text-dark`, `bg-light`, `bg-dark`, `*-subtle` de success/info                                   |
| Encabezado de tabla                       | thead por defecto (ya estilizado en `styles.css`)                                                                                             | `table-dark`                                                                                     |


`styles.css` incluye un **parche defensivo**: si queda un `btn-success` / `btn-info` / `btn-warning` sueltos, se ven como primary/neutro. Igual, en código nuevo preferí las clases de la columna “Usar”.

Referencia rápida de badges de estado (todos con tokens `--accent` / `--danger` / `--fg-muted`):

- `badge-status-active` / `badge-status-blocked` / `badge-status-admin`
- `badge-status-confirmed` / `badge-status-authorized` / `badge-status-rejected` / `badge-status-review`
- `badge-status-regular` / `badge-status-exception`
- `badge-meal` / `badge-neutral` / `badge-role`

---

## Mensajes flash

Canal común vía `flash()` de Flask + `alert` de Bootstrap.

```python
from flask import flash

flash("Usuario creado.", "success")
flash("El correo ya existe.", "error")  # se mapea a alert-danger
```

Categorías útiles: `success`, `info`, `warning`, `danger`. `error` se trata como `danger` en el template.
