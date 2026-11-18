import { ApiError, apiDownload, buildQueryString } from '../../../services/api.js';

const endpoints = {
  requests: '/api/summaries/requests',
  authorizations: '/api/summaries/authorizations',
  deliveries: '/api/summaries/deliveries',
};

export async function downloadSummaryCsv(type, filters) {
  const endpoint = endpoints[type];

  if (!endpoint) {
    throw new Error('Tipo de reporte inválido.');
  }

  if (!filters.start_date || !filters.end_date) {
    throw new ApiError(400, 'missing_dates', 'Seleccioná ambas fechas para exportar.');
  }

  if (filters.start_date > filters.end_date) {
    throw new ApiError(
      400,
      'invalid_dates',
      'La fecha desde no puede ser posterior a la fecha hasta.',
    );
  }

  const query = buildQueryString({ ...filters, formato: 'csv' });
  const filename = `reportes-${type}-${filters.start_date}-${filters.end_date}.csv`;

  await apiDownload(`${endpoint}${query}`, filename);
}
