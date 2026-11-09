<script setup>
import { ref, onMounted } from 'vue';

import EmptyState from '../../components/layout/EmptyState.vue';
import LoadingBlock from '../../components/layout/LoadingBlock.vue';
import ConfirmDialog from '../../components/ui/ConfirmDialog.vue';

const isLoading = ref(true);
const pedidos = ref([]);
const showDialog = ref(false);

onMounted(() => {
  setTimeout(() => {
    isLoading.value = false;
  }, 1000);
});
</script>

<template>
  <div class="p-4">
    <h2 class="mb-4">Pedidos del Sector</h2>

    <!-- Cargando -->
    <LoadingBlock v-if="isLoading" text="Buscando pedidos..." />

    <!-- Sin datos -->
    <EmptyState
      v-else-if="pedidos.length === 0"
      title="No hay pedidos pendientes"
      description="Actualmente no se registran pedidos para tu sector."
    >
      <template #action>
        <button class="btn btn-primary mt-2">Nuevo Pedido</button>
        <!-- Botón falso para probar el ConfirmDialog -->
        <button class="btn btn-danger mt-2 ms-2" @click="showDialog = true">
          Cancelar Pedido
        </button>
      </template>
    </EmptyState>

    <!-- Con datos -->
    <div v-else>
      <p>Acá irá la tabla de pedidos.</p>
    </div>

    <!-- El diálogo que salta por encima de todo -->
    <ConfirmDialog
      v-if="showDialog"
      title="Confirmar cancelación"
      message="¿Estás seguro de que querés cancelar este pedido? Esta acción no se puede deshacer."
      @confirm="showDialog = false"
      @cancel="showDialog = false"
    />
  </div>
</template>
