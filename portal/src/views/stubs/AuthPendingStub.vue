<script setup>
import { ref } from 'vue';
import EmptyState from '../../components/layout/EmptyState.vue';
import LoadingBlock from '../../components/layout/LoadingBlock.vue';

const isLoading = ref(false);
const autorizaciones = ref([]);
</script>

<template>
  <div class="p-4">
    <h2 class="mb-4">Autorizaciones</h2>

    <!-- Estado 1: Cargando -->
    <LoadingBlock v-if="isLoading" text="Buscando autorizaciones..." />

    <!-- Estado 2: Sin datos -->
    <EmptyState
      v-else-if="autorizaciones.length === 0"
      title="Sin autorizaciones"
      description="No se registran autorizaciones."
    >

      <template #action>
        <button class="btn btn-primary mt-2">Nueva Autorizacion</button>
      </template>
    </EmptyState>

    <!-- Estado 3: Con datos -->
    <div v-else>
      <p>Acá irá la tabla de autorizaciones.</p>
    </div>
  </div>
</template>
