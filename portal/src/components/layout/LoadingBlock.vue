<script setup>
defineProps({
  text: {
    type: String,
    default: 'Cargando...',
  },
});
</script>

<template>
  <div class="d-flex flex-column align-items-center justify-content-center p-5 text-muted">
    <div class="spinner-border text-primary mb-3" role="status">
      <span class="visually-hidden">Cargando...</span>
    </div>
    <p class="mb-0">{{ text }}</p>
  </div>
</template>
