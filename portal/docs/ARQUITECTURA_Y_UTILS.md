# Guía de Arquitectura, Servicios y Utilidades del Portal (`portal/src`)

Este documento explica cómo está organizado el frontend del Portal (Vue 3 + Pinia + Vite), qué responsabilidad tiene cada carpeta y archivo compartido, y cómo deben realizarse modificaciones o agregarse nuevas funcionalidades sin duplicar código.

---

## 1. Mapa General de Capas y Responsabilidades

```text
portal/src/
├── services/       # Capa HTTP y acceso a la API REST (sin estado de UI)
├── utils/          # Funciones puras de dominio, formato y validación (sin Vue ni HTTP)
├── composables/    # Lógica reactiva reutilizable de Vue (useModalFocus, useDatePeriod, useTheme)
├── stores/         # Estado global de sesión, configuración, notificaciones y kiosco (Pinia)
├── components/     # Componentes visuales reutilizables y modales por módulo
└── views/          # Pantallas principales asociadas a las rutas de vue-router
```

### Regla de oro para el equipo

1. **Nunca usar `fetch()` directo en vistas, componentes o servicios secundarios:** Todo llamado a la API debe pasar por `apiRequest()` o `apiDownload()` de `src/services/api.js`.
2. **No duplicar regex ni validaciones en componentes `.vue`:** Las validaciones de DNI, nombres y errores `409`/`422` de fichas de personal viven en `src/utils/personnelValidation.js`.
3. **No exponer IDs internos (`#12`, `Sector #4`) en la interfaz:** Siempre mostrar nombres legibles resolviéndolos con los catálogos (`listSectors`, `listMenuTypes`, `resolveMealHours`).

---

## 2. Detalle de `src/services/` (Comunicación con la API)

### `src/services/api.js` — Cliente HTTP Único

- **Responsabilidad:** Centraliza todas las peticiones HTTP al backend Flask (`VITE_API_URL`), adjunta automáticamente el header `Authorization: Bearer <token>`, traduce errores al objeto uniforme `ApiError(status, code, message, fields)` y dispara los interceptores globales de **`401 Unauthorized`** (cierre de sesión) y **`503 Service Unavailable`** (pantalla de mantenimiento).
- **Funciones que exporta:**
  - `apiRequest(path, { method = 'GET', body })`: Realiza peticiones JSON.
  - `apiDownload(path, defaultFilename)`: Descarga archivos binarios o CSV (`Blob`) disparando la descarga en el navegador y respetando los handlers de `401` y `503`.
  - `buildQueryString(params)`: Construye el query string (`?a=1&b=2`) omitiendo automáticamente valores `null`, `undefined` o `''`.
- **Cómo modificar o extender un servicio:**
  ```js
  import { apiRequest, apiDownload, buildQueryString } from './api.js';

  // Ejemplo GET con filtros:
  export function listItems(filters = {}) {
    return apiRequest(`/api/items${buildQueryString(filters)}`);
  }

  // Ejemplo descarga CSV:
  export function downloadItemsCsv(filters = {}) {
    const query = buildQueryString({ ...filters, formato: 'csv' });
    return apiDownload(`/api/items${query}`, 'items.csv');
  }
  ```

### `src/services/pagination.js` — Paginación y Desempaquetado de Catálogos

- **Responsabilidad:** Normalizar las respuestas paginadas o de catálogos de la API.
- **Funciones que exporta:**
  - `readPaginated(payload)`: Devuelve `{ items, page, perPage, total, totalPages }` a partir del envelope `{ data, pagination }`.
  - `fetchAllPages(fetchPage, { maxPages })`: Recorre automáticamente todas las páginas de un endpoint paginado y concatena sus `items`.
  - `unwrapDataArray(payload)`: Devuelve siempre un `Array`, sin importar si la API respondió `[...]` directo o `{ data: [...] }`. **Usar siempre esta función en lugar de escribir `Array.isArray(res) ? res : res?.data || []` en las vistas.**

### Servicios de Dominio (`personnel.js`, `quotas.js`, `sectors.js`, `requests.js`, `authorizations.js`, `summaries.js`, `deliveries.js`, `authorizedMeals.js`)

- **`sectors.js`:**
  - `listSectors({ status = 'activo' })`: Trae todas las páginas de sectores. Si una tabla necesita resolver nombres de sectores históricos o inactivos, llamar `listSectors({ status: 'todos' })`.
- **`quotas.js`:**
  - `listQuotas`, `createQuota`, `updateQuota`, `deleteQuota`, `getSectorQuotas`.
  - `listMenuTypes()`: Devuelve el array normalizado de tipos de menú (`[{ id, name }]`).
- **`personnel.js`:**
  - `getSectorPersonnel`, `searchPersonnel`, `listPersonnelTypes()`, `listActiveResidents()`, `createPersonnel`, `updatePersonnel`, `deletePersonnel`.
- **`summaries.js`:**
  - `getReportsOverview(params)`: panel de `/reportes` (un solo HTTP → pedidos + autorizaciones + entregas + sector + evolución).
  - `getRequestsSummary`, `getAuthorizationsSummary`, `getDeliveriesSummary`: endpoints sueltos (CSV, cambio de agrupamiento de evolución).
  - `downloadSummaryCsv(type, filters)`.
  - Tipos de comida del filtro: usar `resolveMealHours(configStore.mealHours)` (igual que autorizaciones/cupos), no un fetch aparte.

---

## 3. Detalle de `src/utils/` (Funciones Puras y Reglas de Negocio)

Ningún archivo dentro de `src/utils/` depende de componentes Vue ni realiza llamadas HTTP. Si cambia una regla de formato o validación, se modifica **solo acá**.

### `src/utils/personnelValidation.js` — Validación de Personal, Residentes y DNI

- **Responsabilidad:** Centralizar la validación de formularios de personas (tanto `Personal Fijo` del Jefe como `Residentes` en Servicio de Alimentación y validación de DNI en el Kiosco de Comedor).
- **Funciones que exporta:**
  - `isValidDni(value)`: Valida que el DNI tenga 7 u 8 dígitos numéricos (`DNI_REGEX`).
  - `isValidName(value)`: Valida que un nombre o apellido solo contenga letras, tildes, espacios, guion o apóstrofe (`NAME_REGEX`).
  - `isResidentPerson(person, residentTypeId)`: Devuelve `true` si el objeto persona es de tipo **`Residente`** (por `personnel_type.name`, `personnel_type.id` o flag `is_resident`).
  - `emptyPersonnelErrors()`: Devuelve `{ firstName: '', lastName: '', dni: '', menuTypeId: '' }`.
  - `validatePersonnelFields({ firstName, lastName, dni, menuTypeId })`: Ejecuta todas las validaciones de campos obligatorios y formato, devolviendo `{ valid, errors }`.
  - `parsePersonnelApiError(err, fallbackMessage)`: Traduce errores `409 Conflict` (`dni_taken`, `jefe_other_sector`, `jefe_same_sector`) y `422` de `/api/personnel` a `{ fieldErrors, globalError }` para mostrarlos debajo de cada input.

### `src/utils/mealHours.js` — Tipos de Comida y Turno en Curso

- **Responsabilidad:** Resolver el catálogo de comidas y sus horarios configurados desde `GET /api/configuration` sin hardcodear IDs de base de datos.
- **Funciones que exporta:**
  - `resolveMealHours(mealHours)`: Normaliza el array `meal_hours` de `configStore.mealHours`.
  - `isLunchMeal(meal)`: Devuelve `true` si la comida corresponde a **`Almuerzo`** por nombre (usado para excluir el almuerzo en los botones rápidos de residentes rotativos).
  - `getCurrentMeal(mealHours, now)`: Determina qué comida está en curso según la hora oficial argentina.

### `src/utils/dates.js` y `src/utils/cutoff.js` — Fechas y Horario de Corte

- **Responsabilidad:** Todo cálculo de fecha/hora se realiza en la zona horaria **`America/Argentina/Buenos_Aires`**, sin depender del reloj local del navegador.
- **Funciones clave:**
  - `getTodayApiDate()`: Fecha actual en Argentina en formato `YYYY-MM-DD`.
  - `toDisplayDate(ymd)`: Formatea `YYYY-MM-DD` a `dd/mm/aaaa`.
  - `toDisplayDateTime(iso)`: Formatea un timestamp ISO a fecha y hora argentina legible.
  - `formatPeriodKey(key)`: Formatea claves de período (`YYYY-MM-DD` a `dd/mm/aaaa` y `YYYY-MM` a `mm/aaaa`) para tablas y gráficos de evolución.
  - `isOrderDateOpen(targetDateStr, cutoffTimeStr)`: Verifica si una fecha de pedido sigue abierta según la hora de corte (`order_cutoff`).

### `src/utils/catalogs.js` — Constantes de Opciones de Filtros

- **Responsabilidad:** Evitar hardcodear estados de pedido y condiciones en múltiples componentes.
- **Constantes que exporta:**
  - `ORDER_CONDITION_OPTIONS`: Opciones de condición (`Regular`, `Excepción`).
  - `ORDER_STATUS_OPTIONS`: Estados de pedido (`Confirmado`, `En Revisión`, `Autorizado`, `Rechazado`).

### `src/utils/chartTheme.js` — Colores y opciones de Chart.js

- **Responsabilidad:** Opciones base y colores de gráficos de reportes alineados a tokens de `theme.css` (`data-theme`).
- **Funciones que exporta:**
  - `chartColors()`: Paleta (`accent`, `positive`, `tertiary`, `fg`, `fgMuted`, `border`) desde CSS variables.
  - `chartTickGrid()`: Estilos de ticks/grid para ejes.
  - `reportChartOptions({ rotateX })`: Configuración responsive reutilizable para barras/líneas de reportes.

### `src/utils/httpErrors.js` — Mensajes de Error Amigables y Reintentos

- **`isRetryableApiError(error)`:** Devuelve `true` si es un error de red (`status === 0`) o servidor (`500`, `502`, `504`), para mostrar el bloque con botón **"Reintentar"**.
- **`messageForApiError(error, fallback)`:** Extrae el mensaje legible enviado por el backend o devuelve el fallback correspondiente.

---

## 4. Detalle de `src/composables/` (Lógica Reactiva Reutilizable)

### `src/composables/useModalFocus.js` — Accesibilidad y Foco en Modales

- **Responsabilidad:** Evitar repetir `modalRef`, `nextTick()` y `watch(() => props.show)` en cada modal del sistema.
- **Cómo usarlo al crear o modificar un modal:**
  ```vue
  <script setup>
  import { useModalFocus } from '../../composables/useModalFocus.js';

  const props = defineProps({ show: Boolean });
  // Si el modal se controla con props.show:
  const { modalRef, focusModal } = useModalFocus(() => props.show);
  // Si el modal se monta con v-if externo (como ConfirmDialog):
  // const { modalRef } = useModalFocus();
  </script>

  <template>
    <div v-if="show" ref="modalRef" tabindex="-1" role="dialog" aria-modal="true">...</div>
  </template>
  ```

### `src/composables/useDatePeriod.js` — Navegación de Períodos (Día / Semana)

- **Responsabilidad:** Maneja `viewMode` (`'day'` | `'week'`), `startDate`, `endDate`, `periodLabel` y navegación (`navigatePeriod`, `goToToday`, `setSingleDate`, `setRange`).

### `src/components/ui/AppIcon.vue` — Catálogo Centralizado de Íconos SVG (Bootstrap Icons)

- **Responsabilidad:** Evitar bloques `<svg xmlns="..." viewBox="0 0 16 16">...</svg>` repetidos en las plantillas `.vue`.
- **Uso:**
  ```vue
  <AppIcon name="gear" :size="22" />
  <AppIcon name="check-circle-fill" :size="18" class="text-success" />
  ```
- **Cómo agregar un ícono nuevo:** Agregar una nueva entrada en el diccionario `ICON_PATHS` dentro de `src/components/ui/AppIcon.vue` con el array de `{ d: '...' }` de Bootstrap Icons.

### Organización Modular de `src/components/`

Los componentes de módulos grandes se organizan en subcarpetas temáticas en inglés:
- **`components/authorizations/`**:
  - `orders/` (`AuthorizationsFilters`, `AuthorizationsTable`, `OrderDetailModal`, `RejectOrderModal`)
  - `residents/` (`ResidentLunchesModal`, `ResidentFormCard`, `ResidentSelectionList`, `ResidentLunchesResult`)
- **`components/kiosco/`**:
  - `search/` (`SearchDniPanel`, `SearchNamePanel`, `SearchSectorPanel`, `PersonResultRow`, `NumPad`)
  - `delivery/` (`MealStatusCard`, `PickupPicker`, `DeliverySummary`, `SuccessSplash`)
  - `panels/` (`KioskSideDrawer`, `TurnDeliveriesPanel`, `DayTotalsPanel`)
  - `banners/` (`MealInProgressBanner`, `OfflineBanner`)
- **`components/pedidos/`**:
  - `entry/` (`PersonMealGrid`, `OrderPreviewByDay`, `QuotaSummary`, `CutoffBanner`, `PersonnelFixedForm`, `ResidentSearch`)
  - `history/` (`PedidoDetailModal`, `PedidoStatusBadge`)
- **`components/reportes/`**:
  - `charts/` (`ComparisonChart`, `EvolutionChart`, `MenuChart`, `SectorChart`)
  - Filtros, KPIs y tabla general de reportes.

---

## 5. Flujo de Residentes entre Roles (Referencia Rápida)

| Acción                                             | Jefe de Servicio (`/pedidos`)                                                                                                                                                                               | Servicio de Alimentación (`/autorizaciones`)                                                                                                                         |
| :------------------------------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Alta, edición y baja de ficha de Personal Fijo** | **Sí** (acotado automáticamente a su propio sector en `PersonnelFixedForm.vue`).                                                                                                                            | No desde el Portal.                                                                                                                                                  |
| **Alta, edición y baja de ficha de Residente**     | **No** (`403 Forbidden`). Solo puede buscarlos e incorporarlos a su pedido (`ResidentSearch.vue`).                                                                                                          | **Sí**, desde el modal **"Almuerzos Residentes"** (`ResidentLunchesModal.vue`), sin sector fijo (`sector_id: null`).                                                 |
| **Almuerzo de Residentes**                         | Si intenta cargarlo cuando Alimentación ya lo generó, la API responde **`409 Conflict`**. El botón rápido de la fila de residente marca **`3 comidas`** (sin almuerzo) para evitar duplicados accidentales. | Lo genera en forma masiva desde **"Almuerzos Residentes"** (`POST /api/resident-lunches`), ya autorizado en el sector especial `Residentes` y **sin consumir cupo**. |
| **Desayuno, Merienda y Cena de Residentes**        | Los solicita el Jefe dentro del pedido del sector donde rota el residente y **sí consumen el cupo** de ese sector (`Regular` o `Excepción`).                                                                | Los revisa y autoriza junto con el pedido del sector correspondiente.                                                                                                |
