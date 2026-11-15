<script setup>
import { onMounted, ref } from 'vue';
import { useKioskStore } from '@/stores/kiosk';
import { getTurnDeliveries } from '@/services/deliveries.js';
import { getTodayApiDate } from '@/utils/dates.js';

const emit = defineEmits(['close']);
const kioskStore = useKioskStore();

const recentDeliveries = ref([]);
const loading = ref(true);
const errorMessage = ref('');

onMounted(async () => {
  const mealTypeId = kioskStore.mealInProgressId;
  if (!mealTypeId) {
    errorMessage.value = 'No hay comida en curso. Elegila desde el banner.';
    loading.value = false;
    return;
  }

  try {
    const response = await getTurnDeliveries(getTodayApiDate(), mealTypeId);
    recentDeliveries.value = response.data || [];
  } catch (error) {
    console.error('Error al cargar entregas del turno:', error);
    errorMessage.value = 'No se pudieron cargar las entregas del turno.';
  } finally {
    loading.value = false;
  }
});

function formatTime(dateString) {
  if (!dateString) return '';
  return new Date(dateString).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}
</script>

<template>
  <div
    class="position-fixed top-0 start-0 w-100 h-100"
    style="background: rgba(0, 0, 0, 0.5); z-index: 1040"
    @click="emit('close')"
  ></div>

  <div
    class="position-fixed top-0 end-0 h-100 bg-white shadow-lg d-flex flex-column"
    style="width: 400px; z-index: 1050; animation: slideIn 0.3s ease-out"
  >
    <div class="p-4 bg-primary text-white d-flex justify-content-between align-items-center">
      <h4 class="mb-0 fw-bold">Entregas del Turno</h4>
      <button
        class="btn btn-close btn-close-white"
        type="button"
        aria-label="Cerrar"
        @click="emit('close')"
      ></button>
    </div>

    <div class="p-4 flex-grow-1 overflow-auto">
      <p v-if="loading" class="text-muted mb-4">Cargando entregas...</p>
      <p v-else-if="errorMessage" class="text-danger mb-4">{{ errorMessage }}</p>
      <p v-else-if="recentDeliveries.length === 0" class="text-muted mb-4">
        Aún no hay viandas retiradas en este turno.
      </p>
      <template v-else>
        <p class="text-muted mb-4">Últimas viandas retiradas en este turno:</p>
        <div class="list-group">
          <div
            v-for="item in recentDeliveries"
            :key="item.id"
            class="list-group-item p-3"
          >
            <div class="d-flex w-100 justify-content-between align-items-center mb-1">
              <h6 class="mb-0 fw-bold">
                {{ item.meal?.personnel?.name || 'Persona sin nombre' }}
              </h6>
              <small class="text-muted fw-semibold">{{ formatTime(item.delivered_at) }}</small>
            </div>
            <p class="mb-0 fs-6 text-dark">
              {{ item.meal?.meal_type || 'Comida' }} ({{ item.meal?.menu_type || 'General' }})
            </p>
            <small class="text-muted">Sector: {{ item.meal?.sector?.name || 'Sin sector' }}</small>
          </div>
        </div>
      </template>
    </div>
  </div>
</template>

<style scoped>
@keyframes slideIn {
  from {
    transform: translateX(100%);
  }
  to {
    transform: translateX(0);
  }
}
</style>
