// Constantes compartidas de catálogos, opciones de filtros y configuración de gráficos.

export const DEFAULT_MENU_TYPES = [
  { id: 1, name: 'General' },
  { id: 2, name: 'Vegetariano' },
  { id: 3, name: 'Celiaco' },
];

export const ORDER_CONDITION_OPTIONS = [
  { value: 'Regular', label: 'Regular' },
  { value: 'Excepción', label: 'Excepción' },
];

export const ORDER_STATUS_OPTIONS = [
  { value: 'Confirmado', label: 'Confirmado' },
  { value: 'En Revisión', label: 'En Revisión' },
  { value: 'Autorizado', label: 'Autorizado' },
  { value: 'Rechazado', label: 'Rechazado' },
];

export const DEFAULT_CHART_OPTIONS = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      display: false,
    },
  },
  scales: {
    x: {
      ticks: {
        maxRotation: 45,
        minRotation: 0,
        autoSkip: true,
      },
    },
    y: {
      beginAtZero: true,
      ticks: {
        precision: 0,
      },
    },
  },
};
