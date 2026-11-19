<!-- Banner informativo del horario de corte de pedidos -->
<script setup>
import { computed } from 'vue';
import { DEFAULT_ORDER_CUTOFF } from '../../../utils/cutoff.js';

const props = defineProps({
  cutoffTime: {
    type: String,
    default: DEFAULT_ORDER_CUTOFF,
  },
  isOpen: {
    type: Boolean,
    default: true,
  },
  selectedDateDisplay: {
    type: String,
    default: '',
  },
});

const bannerClass = computed(() => {
  return props.isOpen ? 'alert-info' : 'alert-danger';
});
</script>

<template>
  <div class="alert d-flex align-items-center gap-2 mb-3" :class="bannerClass" role="alert">
    <div class="flex-grow-1">
      <div class="fw-semibold">
        Horario límite de carga y modificación: {{ cutoffTime }} hs del día anterior al pedido.
      </div>
      <div v-if="!isOpen && selectedDateDisplay" class="small mt-1 text-danger fw-bold">
        La fecha {{ selectedDateDisplay }} ya superó su horario de corte o es pasada. No se pueden
        cargar ni modificar pedidos para este día.
      </div>
      <div v-else class="small text-muted">
        A las {{ cutoffTime }} en punto la fecha sigue abierta. Recuerde confirmar antes del cierre.
      </div>
    </div>
  </div>
</template>
