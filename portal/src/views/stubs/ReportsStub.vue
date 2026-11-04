<script setup>
import { ref } from 'vue';
import EmptyState from '../../components/layout/EmptyState.vue';
import LoadingBlock from '../../components/layout/LoadingBlock.vue';

const isLoading = ref(false);
const reportes = ref([]);
</script>

<template>
  <div class="p-4">
    <h2 class="mb-4">Reportes del Sector</h2>

    <!-- Estado 1: Cargando -->
    <LoadingBlock v-if="isLoading" text="Buscando reportes..." />

    <!-- Estado 2: Sin datos -->
    <EmptyState
      v-else-if="reportes.length === 0"
      title="No hay reportes pendientes"
      description="Actualmente no se registran reportes para tu sector."
    >

      <template #action>
        <button class="btn btn-primary mt-2">Nuevo Reporte</button>
      </template>
    </EmptyState>

    <!-- Estado 3: Con datos -->
    <div v-else>
      <p>Acá irá la tabla de reportes.</p>
    </div>
  </div>
</template>
