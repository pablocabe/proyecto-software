# Zona horaria

Cómo guardamos y mostramos `created_at` / `updated_at`.

Regla del equipo: **en la base el instante va en UTC**; **la hora de Argentina solo aparece al mostrar** en la pantalla.

Argentina es UTC−3 todo el año (`America/Argentina/Buenos_Aires`).

> Las fechas de la API (`YYYY-MM-DD`, rangos de pedidos) están en `[UTILS.md](./UTILS.md)` → módulo de fechas (`core/utils/dates.py`). Este archivo es solo zona horaria y presentación en Jinja.

---

## En el modelo

Usamos columnas con zona horaria, rellenadas por Postgres:

```python
created_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    server_default=func.now(),
)
updated_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    server_default=func.now(),
    onupdate=func.now(),
)
```

- `DateTime(timezone=True)` → `timestamptz` en Postgres.
- `func.now()` lo evalúa la **base**, no el reloj de Flask.
- `created_at` se setea al insertar; `updated_at` también al actualizar (mientras pasemos por SQLAlchemy).

Ejemplo: si alguien crea un usuario a las 12:43 en Buenos Aires, adentro queda el mismo momento en UTC (`15:43`). Es un solo instante; cambia cómo se *lee*, no qué se *guarda*.

No uses `datetime.now()` de Python para estas columnas: mezclaría el reloj del servidor Flask con el de Postgres.

---

## Docker / `psql`

En `docker-compose.yml` el Postgres tiene `TZ: America/Argentina/Buenos_Aires`. Eso hace que **en la consola** las fechas se vean en hora AR. El valor guardado sigue siendo el instante en UTC.

---

## En las pantallas (Jinja)

La conversión a hora argentina va en el template, con el filtro `hora_ar`:

```jinja
{{ user.created_at | hora_ar }}
```

Vive en `src/web/helpers/jinja_filters.py` y se registra en `create_app`. Sale algo como `27/09/2026 12:43`.
