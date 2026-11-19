<script setup>
import { Bar } from 'vue-chartjs';
import { useReportChart } from '../../../composables/useReportChart.js';

const props = defineProps({
  title: { type: String, required: true },
  description: { type: String, required: true },
  datasetLabel: { type: String, required: true },
  labels: { type: Array, required: true },
  values: { type: Array, required: true },
});

const { chartData, chartOptions } = useReportChart(
  ({ accent }) => ({
    labels: props.labels,
    datasets: [
      {
        label: props.datasetLabel,
        data: props.values,
        backgroundColor: accent,
        maxBarThickness: 80,
      },
    ],
  }),
  { rotateX: true },
);
</script>

<template>
  <section class="card" :aria-label="description">
    <h2>{{ title }}</h2>

    <p v-if="labels.length === 0">No hay datos para los filtros seleccionados.</p>

    <div v-else class="chart-container" aria-hidden="true">
      <Bar :data="chartData" :options="chartOptions" />
    </div>
  </section>
</template>
