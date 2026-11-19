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

import { useTheme } from '../../../composables/useTheme.js';
import { chartColors, reportChartOptions } from '../../../utils/chartTheme.js';

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

const props = defineProps({
  byMenu: {
    type: Object,
    required: true,
  },
});

const { theme } = useTheme();

const chartData = computed(() => {
  theme.value;
  const { accent } = chartColors();
  return {
    labels: Object.keys(props.byMenu),
    datasets: [
      {
        label: 'Pedidos por tipo de menú',
        data: Object.values(props.byMenu),
        backgroundColor: accent,
      },
    ],
  };
});

const chartOptions = computed(() => {
  theme.value;
  return reportChartOptions({ rotateX: true });
});
</script>

<template>
  <section
    class="card menu-chart"
    aria-label="Gráfico de distribución de pedidos por tipo de menú. El detalle está en la tabla siguiente."
  >
    <h2>Distribución de pedidos por tipo de menú</h2>

    <p v-if="Object.keys(byMenu).length === 0">No hay datos para los filtros seleccionados.</p>

    <div v-else class="chart-container" aria-hidden="true">
      <Bar :data="chartData" :options="chartOptions" />
    </div>
  </section>
</template>
