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

import { toDisplayPeriod } from '../../../utils/dates.js';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend);

const props = defineProps({
  groups: {
    type: Array,
    required: true,
  },
});

const chartData = computed(() => ({
  labels: props.groups.map((group) => toDisplayPeriod(group.key)),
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

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  scales: {
    x: {
      ticks: {
        maxRotation: 45,
        minRotation: 0,
        autoSkip: true,
      },
    },
    y: {
      beginAtZero: true,
      ticks: {
        precision: 0,
      },
    },
  },
  plugins: {
    legend: {
      display: false,
    },
  },
};
</script>

<template>
  <section
    class="card evolution-chart"
    aria-label="Gráfico de evolución de pedidos en el período. El detalle está en la tabla siguiente."
  >
    <h2>Evolución de pedidos en el período</h2>

    <p v-if="groups.length === 0">No hay datos para los filtros seleccionados.</p>

    <div v-else class="chart-container" role="img" aria-hidden="true">
      <Line :data="chartData" :options="chartOptions" />
    </div>
  </section>
</template>

<style scoped>
.evolution-chart {
  padding: 1rem;
  margin-top: 1rem;
  min-width: 0;
}

.evolution-chart h2 {
  font-size: 1.1rem;
  margin-bottom: 1rem;
}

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
