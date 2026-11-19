<script setup>
import { computed, nextTick, onMounted, reactive, ref } from 'vue';

import ReportFilters from '../../components/reportes/ReportFilters.vue';
import ReportKpis from '../../components/reportes/ReportKpis.vue';
import ReportTable from '../../components/reportes/ReportTable.vue';

import ComparisonChart from '../../components/reportes/charts/ComparisonChart.vue';
import SectorChart from '../../components/reportes/charts/SectorChart.vue';
import MenuChart from '../../components/reportes/charts/MenuChart.vue';
import EvolutionChart from '../../components/reportes/charts/EvolutionChart.vue';

import {
  getRequestsSummary,
  getAuthorizationsSummary,
  getDeliveriesSummary,
  getMealTypes,
  downloadSummaryCsv,
} from '../../services/summaries.js';
import { listSectors } from '../../services/sectors.js';
import { listMenuTypes } from '../../services/quotas.js';
import { useFeedbackStore } from '../../stores/feedback.js';
import { formatPeriodKey } from '../../utils/dates.js';
import { messageForApiError } from '../../utils/httpErrors.js';

const feedback = useFeedbackStore();

const comparisonColumns = [
  { key: 'concept', label: 'Concepto' },
  { key: 'quantity', label: 'Cantidad' },
];

const comparisonRows = computed(() => [
  {
    concept: 'Pedidas',
    quantity: requestsSummary.value?.total_requested ?? 0,
  },
  {
    concept: 'Autorizadas',
    quantity: authorizationsSummary.value?.total_authorized ?? 0,
  },
  {
    concept: 'Entregadas',
    quantity: deliveriesSummary.value?.total_delivered ?? 0,
  },
]);

const loading = ref(false);
const exporting = ref(false);

const filters = reactive({
  startDate: '',
  endDate: '',
  sectorId: '',
  mealTypeId: '',
  menuTypeId: '',
  condition: '',
  status: '',
});

/** Último «Aplicar» exitoso; export y evolución usan esto, no el form vivo. */
const appliedFilters = ref(null);

const hasActiveFilters = computed(() => Object.values(filters).some((v) => Boolean(v)));
const hasAppliedFilters = computed(() => appliedFilters.value !== null);

const dateErrors = reactive({
  startDate: '',
  endDate: '',
});

const sectors = ref([]);
const mealTypes = ref([]);
const menuTypes = ref([]);
const catalogsError = ref('');
const requestsSummary = ref(null);
const authorizationsSummary = ref(null);
const deliveriesSummary = ref(null);
const sectorSummary = ref(null);
const evolutionSummary = ref(null);
const evolutionGrouping = ref('dia');
const evolutionLoading = ref(false);
const reportsError = ref('');

const mealColumns = [
  { key: 'meal', label: 'Comida' },
  { key: 'requested', label: 'Pedidas' },
];

const mealRows = computed(() => {
  const byMeal = requestsSummary.value?.by_meal || {};
  return Object.entries(byMeal).map(([meal, requested]) => ({ meal, requested }));
});

const menuColumns = [
  { key: 'menu', label: 'Tipo de menú' },
  { key: 'requested', label: 'Pedidas' },
];

const menuRows = computed(() => {
  const byMenu = requestsSummary.value?.by_menu || {};
  return Object.entries(byMenu).map(([menu, requested]) => ({ menu, requested }));
});

const authorizationColumns = [
  { key: 'meal', label: 'Comida' },
  { key: 'requested', label: 'Pedidas' },
  { key: 'authorized', label: 'Autorizadas' },
  { key: 'difference', label: 'Diferencia' },
];

const authorizationRows = computed(() => {
  const byMeal = authorizationsSummary.value?.by_meal || {};
  return Object.entries(byMeal).map(([meal, data]) => ({
    meal,
    requested: data.requested,
    authorized: data.authorized,
    difference: data.difference,
  }));
});

const deliveryColumns = [
  { key: 'meal', label: 'Comida' },
  { key: 'authorized', label: 'Autorizadas' },
  { key: 'delivered', label: 'Entregadas' },
  { key: 'difference', label: 'Diferencia' },
];

const deliveryRows = computed(() => {
  const byMeal = deliveriesSummary.value?.by_meal || {};
  return Object.entries(byMeal).map(([meal, data]) => ({
    meal,
    authorized: data.authorized,
    delivered: data.delivered,
    difference: data.difference,
  }));
});

const sectorColumns = [
  { key: 'sector', label: 'Sector' },
  { key: 'requested', label: 'Pedidas' },
  { key: 'regular', label: 'Regulares' },
  { key: 'exception', label: 'Excepciones' },
  { key: 'resident_lunches', label: 'Almuerzos residentes' },
];

const sectorRows = computed(() => {
  const groups = sectorSummary.value?.groups || [];
  return groups.map((group) => ({
    sector: group.key,
    requested: group.requested,
    regular: group.regular,
    exception: group.exception,
    resident_lunches: group.resident_lunches,
  }));
});

const evolutionColumns = [
  { key: 'date', label: 'Período' },
  { key: 'requested', label: 'Pedidas' },
  { key: 'regular', label: 'Regulares' },
  { key: 'exception', label: 'Excepciones' },
  { key: 'resident_lunches', label: 'Almuerzos residentes' },
];

const evolutionRows = computed(() => {
  const groups = evolutionSummary.value?.groups || [];
  return groups.map((group) => ({
    date: formatPeriodKey(group.key),
    requested: group.requested,
    regular: group.regular,
    exception: group.exception,
    resident_lunches: group.resident_lunches,
  }));
});

function clearSummaries() {
  requestsSummary.value = null;
  authorizationsSummary.value = null;
  deliveriesSummary.value = null;
  sectorSummary.value = null;
  evolutionSummary.value = null;
}

function clearDateErrors() {
  dateErrors.startDate = '';
  dateErrors.endDate = '';
}

function validateDateRange() {
  clearDateErrors();

  if (!filters.startDate) {
    dateErrors.startDate = 'Seleccioná la fecha desde.';
  }
  if (!filters.endDate) {
    dateErrors.endDate = 'Seleccioná la fecha hasta.';
  }
  if (filters.startDate && filters.endDate && filters.startDate > filters.endDate) {
    dateErrors.endDate = 'La fecha desde no puede ser posterior a la fecha hasta.';
  }

  return !dateErrors.startDate && !dateErrors.endDate;
}

function focusFirstDateError() {
  nextTick(() => {
    if (dateErrors.startDate) {
      document.getElementById('reportStartDate')?.focus();
      return;
    }
    if (dateErrors.endDate) {
      document.getElementById('reportEndDate')?.focus();
    }
  });
}

function snapshotFilters(source) {
  return {
    startDate: source.startDate,
    endDate: source.endDate,
    sectorId: source.sectorId,
    mealTypeId: source.mealTypeId,
    menuTypeId: source.menuTypeId,
    condition: source.condition,
    status: source.status,
  };
}

function buildFilterParams(source, extra = {}) {
  return {
    start_date: source.startDate,
    end_date: source.endDate,
    sector_id: source.sectorId,
    meal_type_id: source.mealTypeId,
    menu_type_id: source.menuTypeId,
    condition: source.condition,
    status: source.status,
    ...extra,
  };
}

async function applyFilters() {
  reportsError.value = '';

  if (!validateDateRange()) {
    focusFirstDateError();
    return;
  }

  loading.value = true;
  const params = buildFilterParams(filters);

  try {
    const [requests, authorizations, deliveries, sectorsReport, evolutionReport] =
      await Promise.all([
        getRequestsSummary(params),
        getAuthorizationsSummary(params),
        getDeliveriesSummary(params),
        getRequestsSummary({ ...params, agrupamiento: 'sector' }),
        getRequestsSummary({ ...params, agrupamiento: evolutionGrouping.value }),
      ]);

    requestsSummary.value = requests;
    authorizationsSummary.value = authorizations;
    deliveriesSummary.value = deliveries;
    sectorSummary.value = sectorsReport;
    evolutionSummary.value = evolutionReport;
    appliedFilters.value = snapshotFilters(filters);
  } catch (error) {
    clearSummaries();
    appliedFilters.value = null;
    reportsError.value = messageForApiError(error, 'No se pudieron cargar los reportes.');
  } finally {
    loading.value = false;
  }
}

async function loadEvolution() {
  if (!appliedFilters.value) return;

  evolutionLoading.value = true;
  reportsError.value = '';
  try {
    evolutionSummary.value = await getRequestsSummary(
      buildFilterParams(appliedFilters.value, { agrupamiento: evolutionGrouping.value }),
    );
  } catch (error) {
    evolutionSummary.value = null;
    reportsError.value = messageForApiError(error, 'No se pudo cargar la evolución de pedidos.');
  } finally {
    evolutionLoading.value = false;
  }
}

async function exportReport(type) {
  reportsError.value = '';

  if (!appliedFilters.value) {
    const msg = 'Aplicá los filtros antes de exportar el CSV.';
    reportsError.value = msg;
    feedback.error(msg);
    return;
  }

  exporting.value = true;

  try {
    await downloadSummaryCsv(type, buildFilterParams(appliedFilters.value));
    feedback.success('Reporte CSV descargado con éxito.');
  } catch (error) {
    const msg = messageForApiError(error, 'No se pudo exportar el reporte.');
    reportsError.value = msg;
    feedback.error(msg);
  } finally {
    exporting.value = false;
  }
}

function clearFilters() {
  Object.keys(filters).forEach((key) => {
    filters[key] = '';
  });
  clearSummaries();
  appliedFilters.value = null;
  clearDateErrors();
  reportsError.value = '';
  evolutionGrouping.value = 'dia';
}

async function loadCatalogs() {
  catalogsError.value = '';

  try {
    const [sectorsData, menusData, mealsData] = await Promise.all([
      listSectors(),
      listMenuTypes(),
      getMealTypes(),
    ]);

    sectors.value = sectorsData;
    menuTypes.value = menusData;
    mealTypes.value = mealsData;
  } catch (error) {
    sectors.value = [];
    menuTypes.value = [];
    mealTypes.value = [];
    catalogsError.value = messageForApiError(
      error,
      'No se pudieron cargar los catálogos de filtros.',
    );
  }
}

onMounted(() => {
  loadCatalogs();
});
</script>

<template>
  <section class="reportes">
    <header class="mb-4">
      <h1>Reportes y estadísticas</h1>
      <p class="text-secondary mb-0">
        Consultá los pedidos, autorizaciones y entregas de comidas del hospital.
      </p>
    </header>

    <div
      v-if="catalogsError"
      class="alert alert-warning d-flex flex-wrap align-items-center justify-content-between gap-2"
      role="alert"
    >
      <span>{{ catalogsError }}</span>
      <button
        type="button"
        class="btn btn-outline-warning btn-sm"
        style="min-width: 0"
        @click="loadCatalogs"
      >
        Reintentar catálogos
      </button>
    </div>

    <ReportFilters
      v-model:start-date="filters.startDate"
      v-model:end-date="filters.endDate"
      v-model:sector-id="filters.sectorId"
      v-model:meal-type-id="filters.mealTypeId"
      v-model:menu-type-id="filters.menuTypeId"
      v-model:condition="filters.condition"
      v-model:status="filters.status"
      :start-date-error="dateErrors.startDate"
      :end-date-error="dateErrors.endDate"
      :sectors="sectors"
      :meal-types="mealTypes"
      :menu-types="menuTypes"
      :loading="loading"
      :has-active-filters="hasActiveFilters"
      @apply="applyFilters"
      @clear="clearFilters"
    />

    <div class="d-flex flex-wrap justify-content-end gap-2 mt-3">
      <div class="dropdown reportes-export">
        <button
          type="button"
          class="btn btn-outline-secondary dropdown-toggle reportes-export__btn"
          data-bs-toggle="dropdown"
          data-bs-display="static"
          aria-expanded="false"
          aria-haspopup="true"
          :disabled="loading || exporting || !hasAppliedFilters"
        >
          <span
            v-if="exporting"
            class="spinner-border spinner-border-sm me-2"
            aria-hidden="true"
          ></span>
          <span v-if="exporting" class="visually-hidden" role="status">Exportando. </span>
          Exportar CSV
        </button>

        <ul class="dropdown-menu dropdown-menu-end shadow border-0 reportes-export__menu">
          <li>
            <h6 class="dropdown-header text-wrap mb-0">
              Totales + desglose por comida y menú, con los filtros del último «Aplicar». No incluye
              sector ni evolución día/semana/mes (eso se ve en pantalla).
            </h6>
          </li>
          <li><hr class="dropdown-divider" /></li>
          <li>
            <button
              type="button"
              class="dropdown-item py-2"
              :disabled="exporting || !hasAppliedFilters"
              @click="exportReport('requests')"
            >
              <div class="fw-semibold">Resumen de pedidos</div>
              <div class="small text-muted">Totales, por comida y por menú</div>
            </button>
          </li>
          <li>
            <button
              type="button"
              class="dropdown-item py-2"
              :disabled="exporting || !hasAppliedFilters"
              @click="exportReport('authorizations')"
            >
              <div class="fw-semibold">Resumen de autorizaciones</div>
              <div class="small text-muted">Totales, por comida y por menú</div>
            </button>
          </li>
          <li>
            <button
              type="button"
              class="dropdown-item py-2"
              :disabled="exporting || !hasAppliedFilters"
              @click="exportReport('deliveries')"
            >
              <div class="fw-semibold">Resumen de entregas</div>
              <div class="small text-muted">Totales, por comida y por menú</div>
            </button>
          </li>
        </ul>
      </div>
    </div>

    <div
      v-if="reportsError"
      class="alert alert-danger d-flex flex-wrap align-items-center justify-content-between gap-2 mt-3"
      role="alert"
    >
      <span>{{ reportsError }}</span>
      <button
        v-if="filters.startDate && filters.endDate"
        type="button"
        class="btn btn-outline-danger btn-sm"
        style="min-width: 0"
        :disabled="loading || evolutionLoading || exporting"
        @click="applyFilters"
      >
        Reintentar
      </button>
    </div>

    <div
      v-if="requestsSummary?.total_requested === 0 && !loading"
      class="alert alert-info mt-3"
      role="status"
    >
      No se encontraron pedidos para los filtros seleccionados.
    </div>

    <ReportKpis
      :requests="requestsSummary"
      :authorizations="authorizationsSummary"
      :deliveries="deliveriesSummary"
      :loading="loading"
    />

    <template v-if="requestsSummary && requestsSummary.total_requested > 0">
      <ComparisonChart
        v-if="requestsSummary && authorizationsSummary && deliveriesSummary"
        :requests="requestsSummary"
        :authorizations="authorizationsSummary"
        :deliveries="deliveriesSummary"
      />

      <ReportTable
        v-if="requestsSummary && authorizationsSummary && deliveriesSummary"
        title="Resumen comparativo"
        :columns="comparisonColumns"
        :rows="comparisonRows"
        :loading="loading"
      />

      <ReportTable
        v-if="requestsSummary"
        title="Pedidos por tipo de comida"
        :columns="mealColumns"
        :rows="mealRows"
        :loading="loading"
      />

      <ReportTable
        v-if="authorizationsSummary"
        title="Autorizaciones por tipo de comida"
        :columns="authorizationColumns"
        :rows="authorizationRows"
        :loading="loading"
      />

      <ReportTable
        v-if="deliveriesSummary"
        title="Entregas por tipo de comida"
        :columns="deliveryColumns"
        :rows="deliveryRows"
        :loading="loading"
      />

      <SectorChart v-if="sectorSummary" :groups="sectorSummary.groups || []" />

      <ReportTable
        v-if="sectorSummary"
        title="Pedidos por sector"
        :columns="sectorColumns"
        :rows="sectorRows"
        :loading="loading"
      />

      <MenuChart v-if="requestsSummary" :by-menu="requestsSummary.by_menu || {}" />

      <ReportTable
        v-if="requestsSummary"
        title="Pedidos por tipo de menú"
        :columns="menuColumns"
        :rows="menuRows"
        :loading="loading"
      />

      <div v-if="evolutionSummary" class="mt-3 mb-2">
        <label for="evolution-grouping" class="form-label small fw-semibold">
          Agrupar evolución por:
        </label>

        <select
          id="evolution-grouping"
          v-model="evolutionGrouping"
          class="form-select"
          :disabled="evolutionLoading || loading"
          @change="loadEvolution"
        >
          <option value="dia">Día</option>
          <option value="semana">Semana</option>
          <option value="mes">Mes</option>
        </select>
      </div>

      <EvolutionChart v-if="evolutionSummary" :groups="evolutionSummary.groups || []" />

      <ReportTable
        v-if="evolutionSummary"
        title="Pedidos por período"
        :columns="evolutionColumns"
        :rows="evolutionRows"
        :loading="evolutionLoading"
      />
    </template>
  </section>
</template>
