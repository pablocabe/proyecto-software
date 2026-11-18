import { apiDownload, buildQueryString } from '../../../services/api.js';

const ENDPOINTS = {
  requests: 'requests',
  authorizations: 'authorizations',
  deliveries: 'deliveries',
};

export async function downloadSummaryCsv(type, filters = {}) {
  const endpoint = ENDPOINTS[type];
  if (!endpoint) {
    throw new Error('Tipo de reporte inválido.');
  }

  if (!filters.start_date || !filters.end_date) {
    throw new Error('Seleccioná ambas fechas para exportar.');
  }

  if (filters.start_date > filters.end_date) {
    throw new Error('La fecha desde no puede ser posterior a la fecha hasta.');
  }

  const query = buildQueryString({ ...filters, formato: 'csv' });
  const filename = `reportes-${type}-${filters.start_date}-${filters.end_date}.csv`;
  await apiDownload(`/api/summaries/${endpoint}${query}`, filename);
}
