// Servicios para consultar el personal del sector, buscar residentes y tipos de personal.
import { apiRequest } from './api.js';

/**
 * Lista el personal activo perteneciente al sector del Jefe.
 * @param {number} sectorId
 * @param {Object} [options={}]
 * @param {number} [options.page=1]
 * @param {number} [options.perPage=100]
 */
export async function getSectorPersonnel(sectorId, { page = 1, perPage = 100 } = {}) {
  const query = new URLSearchParams({
    page: String(page),
    per_page: String(perPage),
  });
  return await apiRequest(`/api/sectors/${sectorId}/personnel?${query.toString()}`);
}

/**
 * Busca personas por término (nombre, apellido o DNI).
 * Si se pasa personnelTypeId (ej. tipo Residente), filtra por ese tipo.
 */
export async function searchPersonnel({
  query = '',
  personnelTypeId = null,
  page = 1,
  perPage = 25,
} = {}) {
  const params = new URLSearchParams({
    estado: 'activo',
    page: String(page),
    per_page: String(perPage),
  });
  const trimmed = query.trim();
  if (trimmed) {
    if (/^\d+$/.test(trimmed)) {
      params.set('dni', trimmed);
    } else {
      params.set('name', trimmed);
    }
  }
  if (personnelTypeId) {
    params.set('personnel_type_id', String(personnelTypeId));
  }
  return await apiRequest(`/api/personnel?${params.toString()}`);
}

/**
 * Lista los tipos de personal para obtener el ID de 'Residente' y 'Personal Fijo'.
 */
export async function getPersonnelTypes() {
  return await apiRequest('/api/personnel-types');
}

/**
 * Obtiene el listado completo de tipos de personal disponibles (normalizado en array).
 * @return {Promise<Array<{id: number, name: string}>>}
 */
export async function listPersonnelTypes() {
  try {
    const response = await getPersonnelTypes();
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
