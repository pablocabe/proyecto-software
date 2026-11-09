<script setup>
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

function applyFilters() {
  console.log('Filtros seleccionados:', { ...filters });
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
</template>
