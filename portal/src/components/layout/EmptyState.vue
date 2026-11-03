<script setup>
defineProps({
  title: {
    type: String,
    required: true,
  },
  description: {
    type: String,
    default: 'No hay elementos para mostrar.',
  },
});
</script>

<template>
  <div
    class="d-flex flex-column align-items-center justify-content-center p-5 text-center border rounded bg-body-tertiary shadow-sm"
  >
    <h4 class="fw-normal mb-2">{{ title }}</h4>
    <p class="mb-3 text-body-secondary">{{ description }}</p>
    <slot name="action"></slot>
  </div>
</template>
