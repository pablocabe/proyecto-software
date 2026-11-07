// Servicio para consultar el personal y tipos de personal (/api/personnel, /api/personnel-types).
import { apiRequest } from './api.js';

/**
 * Obtiene el listado completo de tipos de personal disponibles.
 * @return {Promise<Array<{id: number, name: string}>>}
 */
export async function listPersonnelTypes() {
  try {
    const response = await apiRequest('/api/personnel-types');
    return Array.isArray(response) ? response : response?.data || [];
  } catch (error) {
    console.error('Error al listar tipos de personal:', error);
    return [];
  }
}

/**
 * Obtiene el listado de residentes activos del hospital.
 * Identifica el tipo 'Residente' y busca el personal activo correspondiente.
 * @return {Promise<Array<{id: number, dni: string, first_name: string, last_name: string, personnel_type: Object, menu_type: Object}>>}
 */
export async function listActiveResidents() {
  try {
    const types = await listPersonnelTypes();
    const residentType = types.find((t) => (t.name || '').toLowerCase() === 'residente');

    const query = residentType
      ? `?personnel_type_id=${residentType.id}&estado=activo`
      : '?estado=activo';

    const firstPage = await apiRequest(`/api/personnel${query}`);
    let items = Array.isArray(firstPage) ? firstPage : firstPage?.data || [];
    const totalPages = firstPage?.pagination?.total_pages || 1;

    if (totalPages > 1) {
      for (let p = 2; p <= totalPages; p++) {
        const nextPage = await apiRequest(`/api/personnel${query}&page=${p}`);
        const nextItems = Array.isArray(nextPage) ? nextPage : nextPage?.data || [];
        items = items.concat(nextItems);
      }
    }

    if (residentType) {
      return items.filter(
        (p) =>
          p.personnel_type?.id === residentType.id ||
          (p.personnel_type?.name || '').toLowerCase() === 'residente',
      );
    }

    return items.filter((p) => (p.personnel_type?.name || '').toLowerCase() === 'residente');
  } catch (error) {
    console.error('Error al listar residentes activos:', error);
    return [];
  }
}
