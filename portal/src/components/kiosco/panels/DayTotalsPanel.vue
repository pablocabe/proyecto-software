<script setup>
import { onMounted, ref } from 'vue';
import { getDeliveriesSummary } from '@/services/deliveries.js';
import { getTodayApiDate } from '@/utils/dates.js';
import { messageForApiError } from '@/utils/httpErrors.js';
import KioskSideDrawer from './KioskSideDrawer.vue';

const emit = defineEmits(['close']);
const summary = ref(null);
const loading = ref(true);
const errorMessage = ref('');

async function loadTotals() {
  loading.value = true;
  errorMessage.value = '';
  try {
    summary.value = await getDeliveriesSummary(getTodayApiDate());
  } catch (error) {
    errorMessage.value = messageForApiError(error, 'No se pudieron cargar los totales del día.');
  } finally {
    loading.value = false;
  }
}

onMounted(() => {
  loadTotals();
});
</script>

<template>
  <KioskSideDrawer
    title="Totales del Día"
    header-class="bg-success text-white"
    @close="emit('close')"
  >
    <p v-if="loading" class="text-muted mb-4">Calculando totales...</p>
    <div v-else-if="errorMessage" class="mb-4">
      <p class="text-danger mb-2">{{ errorMessage }}</p>
      <button type="button" class="btn btn-outline-primary btn-sm" @click="loadTotals">
        Reintentar
      </button>
    </div>
    <div v-else-if="summary">
      <p class="text-muted mb-4">Resumen de viandas de hoy:</p>

      <ul class="list-group mb-4 fs-5">
        <li
          v-for="(counts, menuName) in summary.by_menu"
          :key="menuName"
          class="list-group-item d-flex justify-content-between align-items-center p-3"
        >
          {{ menuName }}
          <span class="badge bg-primary rounded-pill fs-6">
            {{ counts.delivered }} / {{ counts.authorized }}
          </span>
        </li>
      </ul>

      <div
        class="alert alert-success d-flex justify-content-between align-items-center fs-5 fw-bold p-3 mb-0"
      >
        <span>TOTAL ENTREGADO</span>
        <span>{{ summary.total_delivered }} / {{ summary.total_authorized }}</span>
      </div>
    </div>
  </KioskSideDrawer>
</template>
