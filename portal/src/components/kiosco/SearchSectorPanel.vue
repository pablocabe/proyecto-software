<script setup>
import { ref, onMounted } from 'vue';
import { useKioskStore } from '@/stores/kiosk';
import { listSectors } from '@/services/sectors.js';

const kioskStore = useKioskStore();
const sectors = ref([]);
const loading = ref(true);

onMounted(async () => {
  loading.value = true;
  try {
    sectors.value = await listSectors();
  } catch {
    kioskStore.setErrorMessage('Error al cargar la lista de sectores.');
  } finally {
    loading.value = false;
  }
});

const handleSearch = (sectorId) => {
  kioskStore.searchByQuery('sector', sectorId);
};
</script>

<template>
  <div class="text-center" style="max-width: 600px; margin: 0 auto">
    <div class="d-grid gap-3" style="grid-template-columns: 1fr 1fr">
      <button
        v-for="sector in sectors"
        :key="sector.id"
        class="btn btn-outline-secondary p-4 fs-5 fw-bold"
        @click="handleSearch(sector.id)"
      >
        {{ sector.name }}
      </button>
    </div>

    <p v-if="loading" class="mt-4 text-muted fs-5">Cargando sectores...</p>
    <p v-else-if="sectors.length === 0" class="mt-4 text-muted fs-5">
      No hay sectores disponibles.
    </p>
  </div>
</template>
