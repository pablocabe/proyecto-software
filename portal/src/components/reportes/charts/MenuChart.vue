
<script setup>
import { computed } from 'vue';
import { Bar } from 'vue-chartjs';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Tooltip,
  Legend,
} from 'chart.js';

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

const props = defineProps({
  byMenu: {
    type: Object,
    required: true,
  },
});

const chartData = computed(() => ({
  labels: Object.keys(props.byMenu),
  datasets: [
    {
      label: 'Pedidos por tipo de menú',
      data: Object.values(props.byMenu),
      backgroundColor: '#2563eb',
    },
  ],
}));

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      display: false,
    },
  },
  scales: {
    y: {
      beginAtZero: true,
      ticks: {
        precision: 0,
      },
    },
  },
};
</script>

<template>
  <section class="card menu-chart">
    <h2>Distribución de pedidos por tipo de menú</h2>

    <p v-if="Object.keys(byMenu).length === 0">
      No hay datos para los filtros seleccionados.
    </p>

    <div v-else class="chart-container">
      <Bar :data="chartData" :options="chartOptions" />
    </div>
  </section>
</template>

<style scoped>
.menu-chart {
  padding: 1rem;
  margin-top: 1rem;
}

.menu-chart h2 {
  font-size: 1.1rem;
  margin-bottom: 1rem;
}

.chart-container {
  position: relative;
  height: 320px;
  width: 100%;
}
</style>
