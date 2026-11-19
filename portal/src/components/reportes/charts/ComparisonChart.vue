<script setup>
import { Bar } from 'vue-chartjs';
import { useReportChart } from '../../../composables/useReportChart.js';

const props = defineProps({
  requests: { type: Object, required: true },
  authorizations: { type: Object, required: true },
  deliveries: { type: Object, required: true },
});

const { chartData, chartOptions } = useReportChart(({ accent, positive, tertiary }) => ({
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
}));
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
