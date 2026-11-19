<script setup>
import { onMounted, ref } from 'vue';
import { useKioskStore } from '@/stores/kiosk';
import { getTurnDeliveries } from '@/services/deliveries.js';
import { unwrapDataArray } from '@/services/pagination.js';
import { getTodayApiDate, toDisplayTime } from '@/utils/dates.js';
import { messageForApiError } from '@/utils/httpErrors.js';
import KioskSideDrawer from './KioskSideDrawer.vue';

const emit = defineEmits(['close']);
const kioskStore = useKioskStore();

const recentDeliveries = ref([]);
const loading = ref(true);
const errorMessage = ref('');
const hasMealInProgress = ref(true);

async function loadTurnDeliveries() {
  const mealTypeId = kioskStore.mealInProgressId;
  if (!mealTypeId) {
    hasMealInProgress.value = false;
    errorMessage.value = 'No hay comida en curso. Elegila desde el banner.';
    loading.value = false;
    return;
  }

  hasMealInProgress.value = true;
  loading.value = true;
  errorMessage.value = '';
  try {
    const response = await getTurnDeliveries(getTodayApiDate(), mealTypeId);
    recentDeliveries.value = unwrapDataArray(response);
  } catch (error) {
    errorMessage.value = messageForApiError(error, 'No se pudieron cargar las entregas del turno.');
  } finally {
    loading.value = false;
  }
}

onMounted(() => {
  loadTurnDeliveries();
});
</script>

<template>
  <KioskSideDrawer
    title="Entregas del Turno"
    header-class="bg-primary text-white"
    @close="emit('close')"
  >
    <p v-if="loading" class="text-muted mb-4">Cargando entregas...</p>
    <div v-else-if="errorMessage" class="mb-4">
      <p class="text-danger mb-2">{{ errorMessage }}</p>
      <button
        v-if="hasMealInProgress"
        type="button"
        class="btn btn-outline-primary btn-sm"
        @click="loadTurnDeliveries"
      >
        Reintentar
      </button>
    </div>
    <p v-else-if="recentDeliveries.length === 0" class="text-muted mb-4">
      Aún no hay viandas retiradas en este turno.
    </p>
    <template v-else>
      <p class="text-muted mb-4">Últimas viandas retiradas en este turno:</p>
      <div class="list-group">
        <div v-for="item in recentDeliveries" :key="item.id" class="list-group-item p-3">
          <div class="d-flex w-100 justify-content-between align-items-center mb-1">
            <h6 class="mb-0 fw-bold">
              {{ item.meal?.personnel?.name || 'Persona sin nombre' }}
            </h6>
            <small class="text-muted fw-semibold">{{ toDisplayTime(item.delivered_at) }}</small>
          </div>
          <p class="mb-0 fs-6">
            {{ item.meal?.meal_type || 'Comida' }} ({{ item.meal?.menu_type || 'General' }})
          </p>
          <small class="text-muted">Sector: {{ item.meal?.sector?.name || 'Sin sector' }}</small>
        </div>
      </div>
    </template>
  </KioskSideDrawer>
</template>
