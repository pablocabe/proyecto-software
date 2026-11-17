// Servicio para consultar el catálogo de sectores (/api/sectors).
import { apiRequest, buildQueryString } from './api.js';
import { fetchAllPages } from './pagination.js';

/**
 * Obtiene todos los sectores activos (o todos si se especifica),
 * recorriendo las páginas de la API.
 * @param {Object} options
 * @param {string} [options.status='activo'] - 'activo' o 'todos'.
 * @return {Promise<Array<{id: number, name: string, description: string, is_active: boolean}>>}
 */
export async function listSectors({ status = 'activo' } = {}) {
  return fetchAllPages((page) =>
    apiRequest(`/api/sectors${buildQueryString({ estado: status || undefined, page })}`),
  );
}
