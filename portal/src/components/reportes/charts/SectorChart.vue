<script setup>
import { computed } from 'vue';
import BarReportChart from './BarReportChart.vue';

const props = defineProps({
  groups: {
    type: Array,
    required: true,
  },
});

const labels = computed(() => props.groups.map((group) => group.key));
const values = computed(() => props.groups.map((group) => group.requested));
</script>

<template>
  <BarReportChart
    class="sector-chart"
    title="Distribución de pedidos por sector"
    description="Gráfico de distribución de pedidos por sector. El detalle está en la tabla siguiente."
    dataset-label="Pedidos por sector"
    :labels="labels"
    :values="values"
  />
</template>
