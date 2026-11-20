<script setup>
import { ref, onMounted } from 'vue';
import { apiRequest } from '@/services/api';

const emit = defineEmits(['close']);
const recentDeliveries = ref([]);
const loading = ref(true);

onMounted(async () => {
  try {
    // Calculamos la fecha de hoy en formato YYYY-MM-DD
    const today = new Date().toISOString().split('T')[0];

    // Le pedimos a Flask solo las entregas de hoy
    const response = await apiRequest(`/api/deliveries?date=${today}&per_page=500`);

    // Asumiendo que Flask devuelve { data: [...] } si está paginado, o la lista directa
    recentDeliveries.value = response.data || response || [];
  } catch (error) {
    console.error('Error al cargar entregas recientes:', error);
  } finally {
    loading.value = false;
  }
});

const formatTime = (dateString) => {
  if (!dateString) return '';
  const date = new Date(dateString);
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
};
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
        @click="emit('close')"
        aria-label="Cerrar"
      ></button>
    </div>

    <div class="p-4 flex-grow-1 overflow-auto">
      <p v-if="loading" class="text-muted mb-4">Cargando historial de Flask...</p>
      <p v-else-if="recentDeliveries.length === 0" class="text-muted mb-4">
        Aún no hay viandas retiradas en este turno.
      </p>
      <p v-else class="text-muted mb-4">Últimas viandas retiradas en este turno:</p>

      <div class="list-group">
        <div v-for="item in recentDeliveries" :key="item.id" class="list-group-item p-3">
          <template v-if="item.meal">
            <div class="d-flex w-100 justify-content-between align-items-center mb-1">
              <!-- Ajustá item.name o item.first_name según cómo lo devuelva tu backend -->
              <h6 class="mb-0 fw-bold">{{ item.meal.personnel?.name || 'Persona sin nombre' }}</h6>
              <!-- Usamos processed_at, delivered_at o la fecha que maneje la BD -->
              <small class="text-muted fw-semibold">{{
                formatTime(item.delivered_at || item.created_at)
              }}</small>
            </div>
            <p class="mb-0 fs-6 text-dark">
              ✅ {{ item.meal.meal_type || 'Comida' }} ({{ item.meal.menu_type || 'General' }})
            </p>
            <small class="text-muted">Sector: {{ item.meal.sector?.name || 'Sin sector' }}</small>
          </template>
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
