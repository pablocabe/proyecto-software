<script setup>
import { ref } from 'vue';
import EmptyState from '../../components/layout/EmptyState.vue';
import LoadingBlock from '../../components/layout/LoadingBlock.vue';

const isLoading = ref(false);
const historialPedidos = ref([]);
</script>

<template>
  <div class="p-4">
    <h2 class="mb-4">Historial de Pedidos del Sector</h2>

    <!-- Estado 1: Cargando -->
    <LoadingBlock v-if="isLoading" text="Cargando historial..." />

    <!-- Estado 2: Sin datos -->
    <EmptyState
      v-else-if="historialPedidos.length === 0"
      title="Historial vacio"
      description="Actualmente, el historial de pedidos del sector esta vacio."
    >

      <template #action>
        <button class="btn btn-primary mt-2">Historial</button>
      </template>
    </EmptyState>

    <!-- Estado 3: Con datos -->
    <div v-else>
      <p>Acá irá la tabla del historial de pedidos.</p>
    </div>
  </div>
</template>
