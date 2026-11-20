<script setup>
import { ref } from 'vue';
import { useKioskStore } from '@/stores/kiosk';

const kioskStore = useKioskStore();
const nameQuery = ref('');

const handleSearch = () => {
  if (nameQuery.value.trim() !== '') {
    kioskStore.searchByQuery('name', nameQuery.value);
  }
};
</script>

<template>
  <div class="text-center" style="max-width: 600px; margin: 0 auto;">
    <input
      type="text"
      v-model="nameQuery"
      class="form-control form-control-lg p-3 mb-4 text-center fs-3"
      placeholder="Tocar para escribir nombre..."
    >
    <button
      class="btn btn-primary btn-lg p-3 w-100 fw-bold"
      :disabled="!nameQuery.trim()"
      @click="handleSearch"
    >
      Buscar por Nombre
    </button>
  </div>
</template>
