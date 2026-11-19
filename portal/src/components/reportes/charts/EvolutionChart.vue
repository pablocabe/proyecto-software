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
import { formatPeriodKey } from '../../../utils/dates.js';

import { useTheme } from '../../../composables/useTheme.js';
import { chartColors, reportChartOptions } from '../../../utils/chartTheme.js';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, Tooltip, Legend);

const props = defineProps({
  groups: {
    type: Array,
    required: true,
  },
  /** dia | semana | mes — en semana la clave es el lunes. */
  grouping: {
    type: String,
    default: 'dia',
  },
});

const { theme } = useTheme();

const chartData = computed(() => {
  theme.value;
  const { accent } = chartColors();
  return {
    labels: props.groups.map((group) => formatPeriodKey(group.key, props.grouping)),
    datasets: [
      {
        label: 'Pedidos',
        data: props.groups.map((group) => group.requested),
        borderColor: accent,
        backgroundColor: accent,
        tension: 0.2,
        pointRadius: 6,
        pointHoverRadius: 8,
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
    class="card evolution-chart"
    aria-label="Gráfico de evolución de pedidos en el período. El detalle está en la tabla siguiente."
  >
    <h2>Evolución de pedidos en el período</h2>

    <p v-if="groups.length === 0">No hay datos para los filtros seleccionados.</p>

    <div v-else class="chart-container" aria-hidden="true">
      <Line :data="chartData" :options="chartOptions" />
    </div>
  </section>
</template>
