<script setup>
import { ref, onMounted } from 'vue';
import { useKioskStore } from '@/stores/kiosk';
import { apiRequest } from '@/services/api';

const kioskStore = useKioskStore();
const sectors = ref([]);

onMounted(async () => {
  try {
    // Le pegamos al endpoint real de sectores de tu Flask
    const response = await apiRequest('/api/sectors');

    // Si tu API devuelve { data: [...] } usamos response.data, sino response directo
    sectors.value = response.data || response;
  } catch (error) {
    console.error('Error al cargar los sectores:', error);
    kioskStore.setErrorMessage('Error al cargar la lista de sectores.');
  }
});

const handleSearch = (sectorId) => {
  // Le pasamos el ID real a la store
  kioskStore.searchByQuery('sector', sectorId);
};
</script>

<template>
  <div class="text-center" style="max-width: 600px; margin: 0 auto;">
    <div class="d-grid gap-3" style="grid-template-columns: 1fr 1fr;">

      <button
        v-for="sector in sectors"
        :key="sector.id"
        class="btn btn-outline-secondary p-4 fs-5 fw-bold"
        @click="handleSearch(sector.id)"
      >
        <!-- Ajustá .name o .nombre dependiendo de cómo lo llames en tu base de datos -->
        {{ sector.name || sector.nombre }}
      </button>

    </div>

    <!-- Aviso mientras Flask responde -->
    <p v-if="sectors.length === 0" class="mt-4 text-muted fs-5">
      Cargando sectores de la base de datos...
    </p>
  </div>
</template>
