<script setup>
import { computed } from 'vue';
import { Bar } from 'vue-chartjs';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from 'chart.js';

import { useTheme } from '../../../composables/useTheme.js';
import { chartColors, reportChartOptions } from '../../../utils/chartTheme.js';

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend);

const props = defineProps({
  requests: {
    type: Object,
    required: true,
  },
  authorizations: {
    type: Object,
    required: true,
  },
  deliveries: {
    type: Object,
    required: true,
  },
});

const { theme } = useTheme();

const chartData = computed(() => {
  theme.value;
  const { accent, positive, tertiary } = chartColors();
  return {
    labels: ['Pedidas', 'Autorizadas', 'Entregadas'],
    datasets: [
      {
        label: 'Cantidad de comidas',
        data: [
          props.requests.total_requested,
          props.authorizations.total_authorized,
          props.deliveries.total_delivered,
        ],
        backgroundColor: [accent, positive, tertiary],
      },
    ],
  };
});

const chartOptions = computed(() => {
  theme.value;
  return reportChartOptions();
});
</script>

<template>
  <section
    class="card comparison-chart"
    aria-label="Gráfico de comparación entre comidas pedidas, autorizadas y entregadas. El detalle está en la tabla siguiente."
  >
    <h2>Comparación de pedidos, autorizaciones y entregas</h2>

    <div class="chart-container" aria-hidden="true">
      <Bar :data="chartData" :options="chartOptions" />
    </div>
  </section>
</template>
