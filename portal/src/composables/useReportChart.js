import { computed } from 'vue';
import { useTheme } from './useTheme.js';
import { chartColors, reportChartOptions } from '../utils/chartTheme.js';
import { registerReportCharts } from '../components/reportes/charts/registerReportCharts.js';

registerReportCharts();

/** Datos y opciones reactivas de un chart de reportes (respeta el tema). */
export function useReportChart(buildData, { rotateX = false } = {}) {
  const { theme } = useTheme();

  const chartData = computed(() => {
    theme.value;
    return buildData(chartColors());
  });

  const chartOptions = computed(() => {
    theme.value;
    return reportChartOptions({ rotateX });
  });

  return { chartData, chartOptions };
}
