<script setup>
import { ref, computed, onMounted } from 'vue';
import { apiRequest } from '@/services/api';

const emit = defineEmits(['close']);
const deliveries = ref([]);
const loading = ref(true);

onMounted(async () => {
  try {
    const today = new Date().toISOString().split('T')[0];
    // Traemos las entregas de hoy
    const response = await apiRequest(`/api/deliveries?date=${today}&per_page=500`);
    deliveries.value = response.data || response || [];
  } catch (error) {
    console.error('Error al cargar totales del día:', error);
  } finally {
    loading.value = false;
  }
});

// Calculamos los totales leyendo las viandas reales
const totals = computed(() => {
  const counts = {
    general: 0,
    hiposodico: 0,
    celiaco: 0,
    total: 0,
  };

  deliveries.value.forEach((item) => {
    // Normalizamos el texto por si viene con mayúsculas o acentos desde la base de datos
    const menuType = (item.meal?.menu_type || 'General').toLowerCase();

    if (menuType.includes('hipos')) {
      counts.hiposodico++;
    } else if (menuType.includes('celia') || menuType.includes('tacc')) {
      counts.celiaco++;
    } else {
      counts.general++;
    }
    counts.total++;
  });

  return counts;
});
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
    <div class="p-4 bg-success text-white d-flex justify-content-between align-items-center">
      <h4 class="mb-0 fw-bold">Totales del Día</h4>
      <button
        class="btn btn-close btn-close-white"
        @click="emit('close')"
        aria-label="Cerrar"
      ></button>
    </div>

    <div class="p-4 flex-grow-1">
      <p v-if="loading" class="text-muted mb-4">Calculando totales...</p>
      <div v-else>
        <p class="text-muted mb-4">Resumen de viandas entregadas hoy:</p>

        <ul class="list-group mb-4 fs-5">
          <li class="list-group-item d-flex justify-content-between align-items-center p-3">
            Menú General
            <span class="badge bg-primary rounded-pill fs-6">{{ totals.general }}</span>
          </li>
          <li class="list-group-item d-flex justify-content-between align-items-center p-3">
            Menú Hiposódico
            <span class="badge bg-primary rounded-pill fs-6">{{ totals.hiposodico }}</span>
          </li>
          <li class="list-group-item d-flex justify-content-between align-items-center p-3">
            Menú Celíaco
            <span class="badge bg-primary rounded-pill fs-6">{{ totals.celiaco }}</span>
          </li>
        </ul>

        <div
          class="alert alert-success d-flex justify-content-between align-items-center fs-4 fw-bold p-3"
        >
          <span>TOTAL ENTREGADO:</span>
          <span>{{ totals.total }} viandas</span>
        </div>
      </div>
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
