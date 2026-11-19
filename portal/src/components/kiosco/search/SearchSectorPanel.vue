<script setup>
import { ref, onMounted } from 'vue';
import { useKioskStore } from '@/stores/kiosk';
import { listSectors } from '@/services/sectors.js';
import { messageForApiError } from '@/utils/httpErrors.js';

const kioskStore = useKioskStore();
const sectors = ref([]);
const loading = ref(true);
const loadError = ref('');

async function fetchSectors() {
  loading.value = true;
  loadError.value = '';
  try {
    sectors.value = await listSectors();
  } catch (err) {
    const msg = messageForApiError(err, 'Error al cargar la lista de sectores.');
    loadError.value = msg;
    kioskStore.setErrorMessage(msg);
  } finally {
    loading.value = false;
  }
}

onMounted(() => {
  fetchSectors();
});

const handleSearch = (sectorId) => {
  kioskStore.searchByQuery('sector', sectorId);
};
</script>

<template>
  <div class="text-center" style="max-width: 600px; margin: 0 auto">
    <div v-if="!loading && !loadError" class="d-grid gap-3" style="grid-template-columns: 1fr 1fr">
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
    <div v-else-if="loadError" class="mt-4">
      <p class="text-danger fs-5 mb-2">{{ loadError }}</p>
      <button type="button" class="btn btn-outline-primary btn-lg" @click="fetchSectors">
        Reintentar
      </button>
    </div>
    <p v-else-if="sectors.length === 0" class="mt-4 text-muted fs-5">
      No hay sectores disponibles.
    </p>
  </div>
</template>
