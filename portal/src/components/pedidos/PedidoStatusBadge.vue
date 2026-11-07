<!-- Badge visual para el estado de un pedido (Confirmado, Pendiente, Rechazado) -->
<script setup>
import { computed } from 'vue';

const props = defineProps({
  status: {
    type: String,
    required: true,
  },
});

const badgeClass = computed(() => {
  const s = (props.status || '').toLowerCase();
  if (s.includes('confirm')) {
    return 'badge bg-success-subtle text-success border border-success-subtle';
  }
  if (s.includes('pend') || s.includes('espera')) {
    return 'badge bg-warning-subtle text-warning-emphasis border border-warning-subtle';
  }
  if (s.includes('rechaz') || s.includes('cancel')) {
    return 'badge bg-danger-subtle text-danger border border-danger-subtle';
  }
  return 'badge bg-secondary-subtle text-secondary border border-secondary-subtle';
});
</script>

<template>
  <span :class="['fs-7 px-2 py-1 text-uppercase fw-semibold', badgeClass]">
    {{ status }}
  </span>
</template>

<style scoped>
.fs-7 {
  font-size: 0.8rem;
  letter-spacing: 0.03em;
}
</style>
