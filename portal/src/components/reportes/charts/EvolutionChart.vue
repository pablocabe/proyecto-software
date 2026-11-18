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

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend);

const props = defineProps({
  groups: {
    type: Array,
    required: true,
  },
});

const chartData = computed(() => ({
  labels: props.groups.map((group) => formatPeriod(group.key)),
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
  <section class="card evolution-chart">
    <h2>Evolución de pedidos en el período</h2>

    <p v-if="groups.length === 0" class="text-muted small mb-0">
      No hay datos para los filtros seleccionados.
    </p>

    <div v-else class="chart-container">
      <Line :data="chartData" :options="chartOptions" />
    </div>
  </section>
</template>

<style scoped>
.evolution-chart {
  padding: 1rem;
  margin-top: 1rem;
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
