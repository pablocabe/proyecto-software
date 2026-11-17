// Servicio para consultar el catálogo de sectores (/api/sectors).
import { apiRequest, buildQueryString } from './api.js';
import { readPaginated } from './pagination.js';

/**
 * Obtiene todos los sectores activos (o todos si se especifica),
 * recorriendo las páginas de la API.
 * @param {Object} options
 * @param {string} [options.status='activo'] - 'activo' o 'todos'.
 * @return {Promise<Array<{id: number, name: string, description: string, is_active: boolean}>>}
 */
export async function listSectors({ status = 'activo' } = {}) {
  const base = { estado: status || undefined, page: 1 };
  const first = readPaginated(await apiRequest(`/api/sectors${buildQueryString(base)}`));
  const items = [...first.items];
  const totalPages = first.totalPages || 1;

  for (let page = 2; page <= totalPages; page += 1) {
    const next = readPaginated(
      await apiRequest(`/api/sectors${buildQueryString({ ...base, page })}`),
    );
    items.push(...next.items);
  }

  return items;
}
