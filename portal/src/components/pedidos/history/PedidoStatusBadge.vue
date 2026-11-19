<!-- Badge visual para el estado de un pedido (Confirmado, En Revisión, Autorizado, Rechazado) -->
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
  if (s.includes('autoriz')) {
    return 'badge badge-status-authorized';
  }
  if (s.includes('confirm')) {
    return 'badge badge-status-confirmed';
  }
  if (s.includes('pend') || s.includes('espera') || s.includes('revis')) {
    return 'badge badge-status-review';
  }
  if (s.includes('rechaz') || s.includes('cancel')) {
    return 'badge badge-status-rejected';
  }
  return 'badge badge-status-pending';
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
