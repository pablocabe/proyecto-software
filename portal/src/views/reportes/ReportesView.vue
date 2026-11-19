<script setup>
import { computed, nextTick, onMounted, reactive, ref, watch } from 'vue';

import ReportFilters from '../../components/reportes/ReportFilters.vue';
import ReportKpis from '../../components/reportes/ReportKpis.vue';
import ReportTable from '../../components/reportes/ReportTable.vue';

import ComparisonChart from '../../components/reportes/charts/ComparisonChart.vue';
import SectorChart from '../../components/reportes/charts/SectorChart.vue';
import MenuChart from '../../components/reportes/charts/MenuChart.vue';
import EvolutionChart from '../../components/reportes/charts/EvolutionChart.vue';

import LoadingBlock from '../../components/layout/LoadingBlock.vue';
import EmptyState from '../../components/layout/EmptyState.vue';

import {
  getRequestsSummary,
  getReportsOverview,
  downloadSummaryCsv,
} from '../../services/summaries.js';
import { listSectors } from '../../services/sectors.js';
import { listMenuTypes } from '../../services/quotas.js';
import { useFeedbackStore } from '../../stores/feedback.js';
import { useConfigurationStore } from '../../stores/configuration.js';
import { formatPeriodKey } from '../../utils/dates.js';
import { isRetryableApiError, messageForApiError } from '../../utils/httpErrors.js';
import { resolveMealHours } from '../../utils/mealHours.js';

const feedback = useFeedbackStore();
const configStore = useConfigurationStore();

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
const mealTypes = computed(() => resolveMealHours(configStore.mealHours));
const menuTypes = ref([]);
const catalogsError = ref('');
const catalogsErrorRetryable = ref(false);
const requestsSummary = ref(null);
const authorizationsSummary = ref(null);
const deliveriesSummary = ref(null);
const sectorSummary = ref(null);
const evolutionSummary = ref(null);
const evolutionGrouping = ref('dia');
const evolutionLoading = ref(false);
const reportsError = ref('');
const reportsErrorRetryable = ref(false);

const applyError = computed(() => Boolean(reportsError.value && !appliedFilters.value));
const evolutionError = computed(() =>
  Boolean(reportsError.value && appliedFilters.value && !evolutionSummary.value),
);
const emptyAppliedResults = computed(
  () =>
    Boolean(appliedFilters.value) &&
    !loading.value &&
    !reportsError.value &&
    Boolean(requestsSummary.value) &&
    requestsSummary.value.total_requested === 0,
);

function clearReportsError() {
  reportsError.value = '';
  reportsErrorRetryable.value = false;
}

function setReportsError(error, fallback) {
  reportsError.value = messageForApiError(error, fallback);
  reportsErrorRetryable.value = isRetryableApiError(error);
}

function retryReports() {
  if (applyError.value) {
    applyFilters();
  } else if (evolutionError.value) {
    loadEvolution();
  }
}

let applyReqSeq = 0;
let evolutionReqSeq = 0;

function invalidatePendingReports() {
  applyReqSeq += 1;
  evolutionReqSeq += 1;
  loading.value = false;
  evolutionLoading.value = false;
}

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
  const grouping = evolutionGrouping.value;
  return groups.map((group) => ({
    date: formatPeriodKey(group.key, grouping),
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

watch(
  () => [filters.startDate, filters.endDate],
  () => {
    clearDateErrors();
  },
);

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
  clearReportsError();

  if (!validateDateRange()) {
    focusFirstDateError();
    return;
  }

  const seq = ++applyReqSeq;
  evolutionReqSeq += 1;
  evolutionLoading.value = false;
  loading.value = true;
  clearSummaries();
  const params = buildFilterParams(filters);

  try {
    const overview = await getReportsOverview({
      ...params,
      agrupamiento: evolutionGrouping.value,
    });

    if (seq !== applyReqSeq) return;

    requestsSummary.value = overview.requests;
    authorizationsSummary.value = overview.authorizations;
    deliveriesSummary.value = overview.deliveries;
    sectorSummary.value = overview.by_sector;
    evolutionSummary.value = overview.evolution;
    appliedFilters.value = snapshotFilters(filters);
  } catch (error) {
    if (seq !== applyReqSeq) return;
    clearSummaries();
    appliedFilters.value = null;
    const msg = messageForApiError(error, 'No se pudieron cargar los reportes.');
    if (isRetryableApiError(error)) {
      setReportsError(error, 'No se pudieron cargar los reportes.');
    } else {
      clearReportsError();
      feedback.error(msg);
    }
  } finally {
    if (seq === applyReqSeq) {
      loading.value = false;
    }
  }
}

async function loadEvolution() {
  if (!appliedFilters.value || loading.value) return;

  const seq = ++evolutionReqSeq;
  evolutionLoading.value = true;
  clearReportsError();
  try {
    const evolutionReport = await getRequestsSummary(
      buildFilterParams(appliedFilters.value, { agrupamiento: evolutionGrouping.value }),
    );
    if (seq !== evolutionReqSeq) return;
    evolutionSummary.value = evolutionReport;
  } catch (error) {
    if (seq !== evolutionReqSeq) return;
    evolutionSummary.value = null;
    const msg = messageForApiError(error, 'No se pudo cargar la evolución de pedidos.');
    if (isRetryableApiError(error)) {
      setReportsError(error, 'No se pudo cargar la evolución de pedidos.');
    } else {
      clearReportsError();
      feedback.error(msg);
    }
  } finally {
    if (seq === evolutionReqSeq) {
      evolutionLoading.value = false;
    }
  }
}

async function exportReport(type) {
  if (!appliedFilters.value) {
    feedback.error('Aplicá los filtros antes de exportar el CSV.');
    return;
  }

  exporting.value = true;

  try {
    await downloadSummaryCsv(type, buildFilterParams(appliedFilters.value));
    feedback.success('Reporte CSV descargado con éxito.');
  } catch (error) {
    feedback.error(messageForApiError(error, 'No se pudo exportar el reporte.'));
  } finally {
    exporting.value = false;
  }
}

function clearFilters() {
  invalidatePendingReports();
  Object.keys(filters).forEach((key) => {
    filters[key] = '';
  });
  clearSummaries();
  appliedFilters.value = null;
  clearDateErrors();
  clearReportsError();
  evolutionGrouping.value = 'dia';
}

async function loadCatalogs() {
  catalogsError.value = '';
  catalogsErrorRetryable.value = false;

  const [sectorsResult, menusResult] = await Promise.allSettled([
    listSectors({ status: 'todos' }),
    listMenuTypes(),
  ]);

  sectors.value = sectorsResult.status === 'fulfilled' ? sectorsResult.value : [];
  menuTypes.value = menusResult.status === 'fulfilled' ? menusResult.value : [];

  const failed = [];

  if (sectorsResult.status === 'rejected') {
    failed.push({ name: 'sectores', error: sectorsResult.reason });
  }

  if (menusResult.status === 'rejected') {
    failed.push({ name: 'tipos de menú', error: menusResult.reason });
  }

  if (failed.length === 0) {
    return;
  }

  const message = `No se pudieron cargar: ${failed.map((item) => item.name).join(' y ')}.`;
  const retryable = failed.some((item) => isRetryableApiError(item.error));

  if (retryable) {
    catalogsError.value = message;
    catalogsErrorRetryable.value = true;
  } else {
    feedback.error(message);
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

    <EmptyState
      v-if="catalogsError"
      class="mb-4"
      title="No se pudieron cargar los catálogos"
      :description="catalogsError"
    >
      <template v-if="catalogsErrorRetryable" #action>
        <button type="button" class="btn btn-sm btn-primary mt-2" @click="loadCatalogs">
          Reintentar catálogos
        </button>
      </template>
    </EmptyState>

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
      :busy="evolutionLoading"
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
          :disabled="loading || evolutionLoading || exporting || !hasAppliedFilters"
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
              :disabled="loading || evolutionLoading || exporting || !hasAppliedFilters"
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
              :disabled="loading || evolutionLoading || exporting || !hasAppliedFilters"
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
              :disabled="loading || evolutionLoading || exporting || !hasAppliedFilters"
              @click="exportReport('deliveries')"
            >
              <div class="fw-semibold">Resumen de entregas</div>
              <div class="small text-muted">Totales, por comida y por menú</div>
            </button>
          </li>
        </ul>
      </div>
    </div>

    <LoadingBlock v-if="loading" text="Consultando reportes..." />

    <EmptyState
      v-else-if="applyError"
      class="mt-3"
      title="No se pudieron cargar los reportes"
      :description="reportsError"
    >
      <template v-if="reportsErrorRetryable" #action>
        <button
          type="button"
          class="btn btn-sm btn-primary mt-2"
          :disabled="loading || evolutionLoading || exporting"
          @click="retryReports"
        >
          Reintentar
        </button>
      </template>
    </EmptyState>

    <template v-else>
      <ReportKpis
        :requests="requestsSummary"
        :authorizations="authorizationsSummary"
        :deliveries="deliveriesSummary"
        :loading="false"
      />

      <EmptyState
        v-if="emptyAppliedResults"
        class="mt-3"
        title="No se encontraron pedidos"
        description="No hay pedidos registrados con los filtros seleccionados."
      >
        <template #action>
          <button type="button" class="btn btn-sm btn-outline-secondary mt-2" @click="clearFilters">
            Limpiar filtros
          </button>
        </template>
      </EmptyState>

      <template v-else-if="requestsSummary && requestsSummary.total_requested > 0">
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

        <div class="mt-3 mb-2">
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

        <LoadingBlock v-if="evolutionLoading" text="Consultando evolución..." />

        <EmptyState
          v-else-if="evolutionError"
          class="mt-3"
          title="No se pudo cargar la evolución"
          :description="reportsError"
        >
          <template v-if="reportsErrorRetryable" #action>
            <button
              type="button"
              class="btn btn-sm btn-primary mt-2"
              :disabled="loading || evolutionLoading || exporting"
              @click="retryReports"
            >
              Reintentar
            </button>
          </template>
        </EmptyState>

        <template v-else>
          <EvolutionChart
            v-if="evolutionSummary"
            :groups="evolutionSummary.groups || []"
            :grouping="evolutionGrouping"
          />

          <ReportTable
            title="Pedidos por período"
            :columns="evolutionColumns"
            :rows="evolutionRows"
            :loading="false"
          />
        </template>
      </template>
    </template>
  </section>
</template>
