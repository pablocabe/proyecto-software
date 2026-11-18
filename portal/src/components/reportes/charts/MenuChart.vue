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
import { DEFAULT_CHART_OPTIONS } from '../../../utils/catalogs.js';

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
</script>

<template>
  <section
    class="card menu-chart"
    aria-label="Gráfico de distribución de pedidos por tipo de menú. El detalle está en la tabla siguiente."
  >
    <h2>Distribución de pedidos por tipo de menú</h2>

    <p v-if="Object.keys(byMenu).length === 0">No hay datos para los filtros seleccionados.</p>

    <div v-else class="chart-container" role="img" aria-hidden="true">
      <Bar :data="chartData" :options="DEFAULT_CHART_OPTIONS" />
    </div>
  </section>
</template>
