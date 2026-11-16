<script setup>
defineEmits(['newSearch']);
</script>

<template>
  <div class="text-center w-100">
    <h2 class="display-4 text-success mb-4">¡Entrega Registrada!</h2>
    <p class="text-muted">Volviendo al inicio en unos segundos...</p>
    <button
      class="btn btn-primary btn-lg p-3 mt-4 w-100"
      style="max-width: 300px; min-height: 48px"
      @click="$emit('newSearch')"
    >
      Nueva Búsqueda
    </button>
  </div>
</template>
