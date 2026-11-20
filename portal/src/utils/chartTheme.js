/** Colores y ejes de Chart.js desde tokens de `theme.css` (`data-theme`). */

function cssVar(name, fallback) {
  if (typeof document === 'undefined') return fallback;
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return value || fallback;
}

/** Paleta de charts leída de tokens CSS del tema activo. */
export function chartColors() {
  return {
    accent: cssVar('--accent', '#37003c'),
    positive: cssVar('--positive', '#0f766e'),
    tertiary: cssVar('--chart-tertiary', '#b45309'),
    fg: cssVar('--fg', '#140f16'),
    fgMuted: cssVar('--fg-muted', '#5c5663'),
    border: cssVar('--border', '#ddd8e0'),
  };
}

/** Estilos de ticks y grilla alineados al tema. */
export function chartTickGrid() {
  const { fgMuted, border } = chartColors();
  return {
    ticks: {
      color: fgMuted,
      precision: 0,
    },
    grid: {
      color: border,
    },
  };
}

/** Opciones base para barras/líneas responsive del módulo reportes. */
export function reportChartOptions({ rotateX = false } = {}) {
  const axis = chartTickGrid();
  return {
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
          ...axis.ticks,
          ...(rotateX
            ? {
                maxRotation: 45,
                minRotation: 0,
                autoSkip: true,
              }
            : {}),
        },
        grid: axis.grid,
      },
      y: {
        beginAtZero: true,
        ticks: axis.ticks,
        grid: axis.grid,
      },
    },
  };
}
