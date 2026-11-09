<script setup>
import ReportKpis from '../../components/reportes/ReportKpis.vue';
import {
  getRequestsSummary,
  getAuthorizationsSummary,
  getDeliveriesSummary,
} from '../../modules/reportes/services/summariesApi.js';
import { reactive, ref } from 'vue';
import ReportFilters from '../../components/reportes/ReportFilters.vue';
import { onMounted } from 'vue';
import { listSectors } from '../../services/sectors.js';
import { getMenuTypes } from '../../services/quotas.js';
import { getMealTypes } from '../../modules/reportes/services/catalogsApi.js';
const loading = ref(false);

const filters = reactive({
  startDate: '',
  endDate: '',
  sectorId: '',
  mealTypeId: '',
  menuTypeId: '',
  condition: '',
});

const sectors = ref([]);
const mealTypes = ref([]);
const menuTypes = ref([]);
const requestsSummary = ref(null);
const authorizationsSummary = ref(null);
const deliveriesSummary = ref(null);
const reportsError = ref('');

async function applyFilters() {
  if (filters.startDate && filters.endDate && filters.startDate > filters.endDate) {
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
  };

  try {
    const [requests, authorizations, deliveries] = await Promise.all([
      getRequestsSummary(params),
      getAuthorizationsSummary(params),
      getDeliveriesSummary(params),
    ]);

    requestsSummary.value = requests;
    authorizationsSummary.value = authorizations;
    deliveriesSummary.value = deliveries;
  } catch (error) {
    reportsError.value = error.message || 'No se pudieron cargar los reportes.';
  } finally {
    loading.value = false;
  }
}

function clearFilters() {
  Object.keys(filters).forEach((key) => {
    filters[key] = '';
  });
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
      :sectors="sectors"
      :meal-types="mealTypes"
      :menu-types="menuTypes"
      :loading="loading"
      @apply="applyFilters"
      @clear="clearFilters"
    />
  </section>

  <div v-if="reportsError" class="alert alert-danger" role="alert">
    {{ reportsError }}
  </div>

  <ReportKpis
    :requests="requestsSummary"
    :authorizations="authorizationsSummary"
    :deliveries="deliveriesSummary"
    :loading="loading"
  />
</template>
