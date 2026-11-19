<script setup>
import AppIcon from '@/components/ui/AppIcon.vue';

defineEmits(['newSearch']);
</script>

<template>
  <div class="text-center w-100">
    <div class="text-success mb-3" aria-hidden="true">
      <AppIcon name="check-circle-fill" :size="64" />
    </div>
    <h2 class="display-4 text-success fw-bold mb-3">¡Entrega Registrada!</h2>
    <p class="text-muted fs-5">Volviendo al inicio en unos segundos...</p>
    <button
      class="btn btn-primary btn-lg p-3 mt-4 w-100"
      style="max-width: 300px; min-height: 48px"
      @click="$emit('newSearch')"
    >
      Nueva Búsqueda
    </button>
  </div>
</template>
