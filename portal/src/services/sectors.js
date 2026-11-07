// Servicio para consultar el catálogo de sectores (/api/sectors).
import { apiRequest } from './api.js';

/**
 * Obtiene el listado de sectores activos (o todos si se especifica).
 * @param {Object} options
 * @param {string} [options.status='activo'] - 'activo' o 'todos'.
 * @return {Promise<Array<{id: number, name: string, description: string, is_active: boolean}>>}
 */
export async function listSectors({ status = 'activo' } = {}) {
  const query = status ? `?estado=${encodeURIComponent(status)}` : '';
  const response = await apiRequest(`/api/sectors${query}`);
  // Normalizar array según si viene envuelto en { data: [...] } o directo
  return Array.isArray(response) ? response : response.data || [];
}
