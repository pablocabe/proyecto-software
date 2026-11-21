<script setup>
import { Line } from 'vue-chartjs';
import { formatPeriodKey } from '../../../utils/dates.js';
import { useReportChart } from '../../../composables/useReportChart.js';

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

const { chartData, chartOptions } = useReportChart(
  ({ accent }) => ({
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
  }),
  { rotateX: true },
);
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
