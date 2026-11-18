<script setup>
import { computed, onMounted, reactive, ref } from 'vue';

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
} from '../../modules/reportes/services/summariesApi.js';

import { getMealTypes } from '../../modules/reportes/services/catalogsApi.js';
import { downloadSummaryCsv } from '../../modules/reportes/services/summariesCsv.js';

import { listSectors } from '../../services/sectors.js';
import { getMenuTypes } from '../../services/quotas.js';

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

const filters = reactive({
  startDate: '',
  endDate: '',
  sectorId: '',
  mealTypeId: '',
  menuTypeId: '',
  condition: '',
  status: '',
});

const sectors = ref([]);
const mealTypes = ref([]);
const menuTypes = ref([]);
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

  return Object.entries(byMeal).map(([meal, requested]) => ({
    meal,
    requested,
  }));
});

const menuColumns = [
  { key: 'menu', label: 'Tipo de menú' },
  { key: 'requested', label: 'Pedidas' },
];

const menuRows = computed(() => {
  const byMenu = requestsSummary.value?.by_menu || {};

  return Object.entries(byMenu).map(([menu, requested]) => ({
    menu,
    requested,
  }));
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

function formatPeriod(key) {
  if (!key) return '';

  if (/^\d{4}-\d{2}-\d{2}$/.test(key)) {
    const [year, month, day] = key.split('-');
    return `${day}/${month}/${year}`;
  }

  if (/^\d{4}-\d{2}$/.test(key)) {
    const [year, month] = key.split('-');
    return `${month}/${year}`;
  }

  return key;
}

const evolutionRows = computed(() => {
  const groups = evolutionSummary.value?.groups || [];

  return groups.map((group) => ({
    date: formatPeriod(group.key),
    requested: group.requested,
    regular: group.regular,
    exception: group.exception,
    resident_lunches: group.resident_lunches,
  }));
});

async function applyFilters() {
  if (!filters.startDate || !filters.endDate) {
    reportsError.value = 'Tenés que seleccionar una fecha desde y una fecha hasta.';
    return;
  }

  if (filters.startDate > filters.endDate) {
    reportsError.value = 'La fecha desde no puede ser posterior a la fecha hasta.';
    return;
  }

  loading.value = true;
  reportsError.value = '';

  const params = {
    start_date: filters.startDate,
    end_date: filters.endDate,
    sector_id: filters.sectorId,
    meal_type_id: filters.mealTypeId,
    menu_type_id: filters.menuTypeId,
    condition: filters.condition,
    status: filters.status,
  };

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
  } catch (error) {
    reportsError.value = error.message || 'No se pudieron cargar los reportes.';
  } finally {
    loading.value = false;
  }
}

async function loadEvolution() {
  if (!filters.startDate || !filters.endDate) {
    return;
  }

  evolutionLoading.value = true;

  const params = {
    start_date: filters.startDate,
    end_date: filters.endDate,
    sector_id: filters.sectorId,
    meal_type_id: filters.mealTypeId,
    menu_type_id: filters.menuTypeId,
    condition: filters.condition,
    status: filters.status,
    agrupamiento: evolutionGrouping.value,
  };

  try {
    evolutionSummary.value = await getRequestsSummary(params);
  } catch (error) {
    reportsError.value = error.message || 'No se pudo cargar la evolución de pedidos.';
  } finally {
    evolutionLoading.value = false;
  }
}

const exporting = ref(false);

async function exportReport(type) {
  if (!filters.startDate || !filters.endDate) {
    reportsError.value = 'Tenés que seleccionar ambas fechas para exportar.';
    return;
  }

  if (filters.startDate > filters.endDate) {
    reportsError.value = 'La fecha desde no puede ser posterior a la fecha hasta.';
    return;
  }

  exporting.value = true;
  reportsError.value = '';

  const params = {
    start_date: filters.startDate,
    end_date: filters.endDate,
    sector_id: filters.sectorId,
    meal_type_id: filters.mealTypeId,
    menu_type_id: filters.menuTypeId,
    condition: filters.condition,
    status: filters.status,
  };

  try {
    await downloadSummaryCsv(type, params);
  } catch (error) {
    reportsError.value = error.message || 'No se pudo exportar el reporte.';
  } finally {
    exporting.value = false;
  }
}

function clearFilters() {
  Object.keys(filters).forEach((key) => {
    filters[key] = '';
  });

  requestsSummary.value = null;
  authorizationsSummary.value = null;
  deliveriesSummary.value = null;
  sectorSummary.value = null;
  evolutionSummary.value = null;

  reportsError.value = '';
  evolutionGrouping.value = 'dia';
}

async function loadCatalogs() {
  try {
    const [sectorsData, menusResponse, mealsData] = await Promise.all([
      listSectors(),
      getMenuTypes(),
      getMealTypes(),
    ]);

    sectors.value = sectorsData;
    menuTypes.value = Array.isArray(menusResponse) ? menusResponse : menusResponse.data || [];
    mealTypes.value = mealsData;
  } catch (error) {
    console.error('Error al cargar los catálogos de reportes:', error);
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
      <p class="text-secondary">
        Consultá los pedidos, autorizaciones y entregas de comidas del hospital.
      </p>
    </header>

    <ReportFilters
      v-model:start-date="filters.startDate"
      v-model:end-date="filters.endDate"
      v-model:sector-id="filters.sectorId"
      v-model:meal-type-id="filters.mealTypeId"
      v-model:menu-type-id="filters.menuTypeId"
      v-model:condition="filters.condition"
      v-model:status="filters.status"
      :sectors="sectors"
      :meal-types="mealTypes"
      :menu-types="menuTypes"
      :loading="loading"
      @apply="applyFilters"
      @clear="clearFilters"
    />

    <div class="d-flex justify-content-end mt-3">
      <div class="dropdown">
        <button
          type="button"
          class="btn btn-outline-secondary dropdown-toggle"
          data-bs-toggle="dropdown"
          aria-expanded="false"
          :disabled="loading || exporting"
        >
          <span
            v-if="exporting"
            class="spinner-border spinner-border-sm me-2"
            role="status"
            aria-hidden="true"
          ></span>
          Exportar CSV
        </button>

        <ul class="dropdown-menu dropdown-menu-end shadow border-0">
          <li>
            <button
              type="button"
              class="dropdown-item py-2"
              :disabled="exporting"
              @click="exportReport('requests')"
            >
              <div class="fw-semibold">Resumen de pedidos</div>
              <div class="small text-muted">Cantidades de viandas solicitadas</div>
            </button>
          </li>

          <li>
            <button
              type="button"
              class="dropdown-item py-2"
              :disabled="exporting"
              @click="exportReport('authorizations')"
            >
              <div class="fw-semibold">Resumen de autorizaciones</div>
              <div class="small text-muted">Pedidos solicitados y autorizados</div>
            </button>
          </li>

          <li>
            <button
              type="button"
              class="dropdown-item py-2"
              :disabled="exporting"
              @click="exportReport('deliveries')"
            >
              <div class="fw-semibold">Resumen de entregas</div>
              <div class="small text-muted">Viandas autorizadas y entregadas</div>
            </button>
          </li>
        </ul>
      </div>
    </div>

    <div
      v-if="reportsError"
      class="alert alert-danger d-flex flex-wrap align-items-center justify-content-between gap-2"
      role="alert"
    >
      <span>{{ reportsError }}</span>

      <button
        v-if="filters.startDate && filters.endDate"
        type="button"
        class="btn btn-outline-danger btn-sm"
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

      <div v-if="evolutionSummary" class="mb-3">
        <label for="evolution-grouping">Agrupar evolución por:</label>

        <select
          id="evolution-grouping"
          v-model="evolutionGrouping"
          class="form-select"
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
