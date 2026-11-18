import { ApiError, readAccessToken } from '../../../services/api.js';

const API_URL = import.meta.env.VITE_API_URL?.replace(/\/+$/, '');

export async function downloadSummaryCsv(type, filters) {
  const endpoints = {
    requests: 'requests',
    authorizations: 'authorizations',
    deliveries: 'deliveries',
  };

  if (!endpoints[type]) {
    throw new Error('Tipo de reporte inválido.');
  }

  if (!filters.start_date || !filters.end_date) {
    throw new Error('Seleccioná ambas fechas para exportar.');
  }

  if (filters.start_date > filters.end_date) {
    throw new Error('La fecha desde no puede ser posterior a la fecha hasta.');
  }

  if (!API_URL) {
    throw new Error('Falta configurar VITE_API_URL.');
  }

  const url = new URL(`${API_URL}/api/summaries/${endpoints[type]}`);

  Object.entries({ ...filters, formato: 'csv' }).forEach(([key, value]) => {
    if (value !== null && value !== undefined && value !== '') {
      url.searchParams.set(key, value);
    }
  });

  const token = readAccessToken();

  if (!token) {
    throw new ApiError(401, 'unauthorized', 'Tenés que iniciar sesión para exportar.');
  }

  let response;

  try {
    response = await fetch(url, {
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: 'text/csv',
      },
    });
  } catch {
    throw new ApiError(0, 'network', 'No se pudo conectar con el servidor.');
  }

  if (!response.ok) {
    const payload = await response.json().catch(() => null);

    throw new ApiError(
      response.status,
      payload?.error?.code || 'http_error',
      payload?.error?.message || 'No se pudo exportar el reporte.',
    );
  }

  const blob = await response.blob();
  const fileUrl = URL.createObjectURL(blob);

  const link = document.createElement('a');
  link.href = fileUrl;
  link.download = `reportes-${type}-${filters.start_date}-${filters.end_date}.csv`;

  document.body.appendChild(link);
  link.click();
  link.remove();

  setTimeout(() => URL.revokeObjectURL(fileUrl), 1000);
}
