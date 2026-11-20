# Reportes — justificaciones de diseño 

Documento de defensa por cada ítem que se decidió no cambiar y por qué.

## Defensas

### #1 — CSV sin sector ni evolución

Los archivos CSV exportan los resúmenes de pedidos, autorizaciones y entregas correspondientes a los filtros aplicados. Incluyen los totales y el desglose por comida y tipo de menú. La distribución por sector y la evolución temporal se presentan en los gráficos y tablas de Reportes.

**En código:** el menú de export declara el alcance (“sin sector ni evolución”). El export usa el snapshot `appliedFilters` del último «Aplicar».

### #2 — Inputs `type="date"`

Utilizamos el selector de fechas nativo del navegador para mantener la consistencia con las demás pantallas del sistema. Las fechas presentadas en los resultados se muestran en formato día/mes/año, mientras que la API utiliza el formato ISO.

**En código:** `ReportFilters` con `type="date"` y `lang="es-AR"`; tablas/gráficos vía `formatPeriodKey` / `dd/mm/aaaa`.

### #3 — “Consultar entregas” en reportes

En Reportes implementamos la consulta de entregas mediante estadísticas y totales consolidados, permitiendo analizar las cantidades entregadas y compararlas con los pedidos y autorizaciones. El detalle operativo de las entregas se maneja en el módulo correspondiente.

**En código:** KPIs + overview de entregas + gráfico Comparación; listado nominal en flujos de comedor/kiosco (`GET /api/deliveries`).

### #4 — Validación de fechas vista ↔ CSV

Se mantienen las validaciones actuales porque, aunque hay una pequeña duplicación, cumplen funciones distintas.

- En `ReportesView.vue`, `validateDateRange()` se encarga de validar las fechas ingresadas por el usuario, mostrar los errores y controlar que el rango no supere los 366 días.
- En `summaries.js`, `downloadSummaryCsv()` mantiene una validación mínima para evitar que se intente exportar sin fechas o con un rango invertido.

Si bien desde Reportes se exporta utilizando `appliedFilters`, que ya fueron validados, este servicio también se reutiliza desde Autorizaciones. Por eso conviene que tenga sus propias comprobaciones básicas y no dependa completamente de la validación de una vista.

**Matiz:** `downloadSummaryCsv()` mantiene una validación mínima de fechas obligatorias y orden. El límite de 366 días se controla en `ReportesView.vue`. La API de summaries valida las fechas obligatorias y el orden del rango al exportar CSV, devolviendo HTTP 400 cuando estas condiciones no se cumplen.

### #5 — `_build_*` parecidos en SummaryService

Se mantiene como está porque, si bien las funciones tienen lógica repetida, el servicio funciona correctamente. Se recomendó hacer esta refactorización solo si se volvía a modificar esa parte del backend, cosa que no fue necesaria.

**En código:** `refactor/reportes-limpieza` tocó solo `portal/`; no hubo cambios en `summary_service.py`.

### #6 — KPIs en `—` antes del primer apply

Se mantienen los KPIs con `—` antes de aplicar filtros porque todavía no se realizó ninguna consulta. De esta manera, diferenciamos cuando no hay datos consultados de cuando el resultado de una consulta es realmente cero.

### #7 — Condición UI Regular / Excepción / vacío

Se mantiene como está porque el filtro de condición ya funciona correctamente. La interfaz permite seleccionar Regular, Excepción o dejarlo vacío para incluir todas. No es necesario enviar el valor literal `todas`, ya que el backend se encarga de normalizarlo.
