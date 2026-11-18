<script setup>
import { computed } from 'vue';
import { Line } from 'vue-chartjs';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Legend,
} from 'chart.js';
import { DEFAULT_CHART_OPTIONS } from '../../../utils/catalogs.js';
import { formatPeriodKey } from '../../../utils/dates.js';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend);

const props = defineProps({
  groups: {
    type: Array,
    required: true,
  },
});

const chartData = computed(() => ({
  labels: props.groups.map((group) => formatPeriodKey(group.key)),
  datasets: [
    {
      label: 'Pedidos',
      data: props.groups.map((group) => group.requested),
      borderColor: '#2563eb',
      backgroundColor: '#2563eb',
      tension: 0.2,
      pointRadius: 6,
      pointHoverRadius: 8,
    },
  ],
}));
</script>

<template>
  <section
    class="card border-0 shadow-sm mt-3 p-3"
    aria-label="Gráfico de evolución de pedidos en el período. El detalle está en la tabla siguiente."
  >
    <h2 class="h6 fw-bold mb-3">Evolución de pedidos en el período</h2>

    <p v-if="groups.length === 0" class="text-muted small mb-0">
      No hay datos para los filtros seleccionados.
    </p>

    <div v-else class="chart-container" role="img" aria-hidden="true">
      <Line :data="chartData" :options="DEFAULT_CHART_OPTIONS" />
    </div>
  </section>
</template>

<style scoped>
.chart-container {
  position: relative;
  width: 100%;
  height: 280px;
}

@media (min-width: 768px) {
  .chart-container {
    height: 320px;
  }
}
</style>
