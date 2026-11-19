<script setup>
import { computed } from 'vue';
import BarReportChart from './BarReportChart.vue';

const props = defineProps({
  byMenu: {
    type: Object,
    required: true,
  },
});

const labels = computed(() => Object.keys(props.byMenu));
const values = computed(() => Object.values(props.byMenu));
</script>

<template>
  <BarReportChart
    class="menu-chart"
    title="Distribución de pedidos por tipo de menú"
    description="Gráfico de distribución de pedidos por tipo de menú. El detalle está en la tabla siguiente."
    dataset-label="Pedidos por tipo de menú"
    :labels="labels"
    :values="values"
  />
</template>
