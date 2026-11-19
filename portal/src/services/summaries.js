// Servicio para consultar resúmenes estadísticos (/api/summaries/*) y exportar CSV.
import { apiDownload, apiRequest, buildQueryString } from './api.js';

const SUMMARY_TYPES = {
  requests: { endpoint: 'requests', slug: 'pedidos' },
  authorizations: { endpoint: 'authorizations', slug: 'autorizaciones' },
  deliveries: { endpoint: 'deliveries', slug: 'entregas' },
};

export function getRequestsSummary(params = {}) {
  return apiRequest(`/api/summaries/requests${buildQueryString(params)}`);
}

export function getAuthorizationsSummary(params = {}) {
  return apiRequest(`/api/summaries/authorizations${buildQueryString(params)}`);
}

export function getDeliveriesSummary(params = {}) {
  return apiRequest(`/api/summaries/deliveries${buildQueryString(params)}`);
}

/** Panel de reportes: un solo request (pedidos + auth + entregas + sector + evolución). */
export function getReportsOverview(params = {}) {
  return apiRequest(`/api/summaries/overview${buildQueryString(params)}`);
}

export async function downloadSummaryCsv(type, filters = {}, customFilename = null) {
  const summaryType = SUMMARY_TYPES[type];

  if (!summaryType) {
    throw new Error('Tipo de reporte inválido.');
  }

  if (!filters.start_date || !filters.end_date) {
    throw new Error('Seleccioná ambas fechas para exportar.');
  }

  if (filters.start_date > filters.end_date) {
    throw new Error('La fecha desde no puede ser posterior a la fecha hasta.');
  }

  const query = buildQueryString({ ...filters, formato: 'csv' });
  const filename =
    customFilename || `reportes-${summaryType.slug}-${filters.start_date}-${filters.end_date}.csv`;

  await apiDownload(`/api/summaries/${summaryType.endpoint}${query}`, filename);
}
