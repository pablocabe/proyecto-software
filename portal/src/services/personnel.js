// Servicios para consultar el personal del sector, buscar residentes y tipos de personal.
import { apiRequest, buildQueryString } from './api.js';
import { fetchAllPages, unwrapDataArray } from './pagination.js';
import { isResidentPerson } from '../utils/personnelValidation.js';

/**
 * Lista el personal activo perteneciente al sector del Jefe.
 * @param {number} sectorId
 * @param {Object} [options={}]
 * @param {number} [options.page=1]
 * @param {number} [options.perPage=100]
 */
export async function getSectorPersonnel(sectorId, { page = 1, perPage = 100 } = {}) {
  return await apiRequest(
    `/api/sectors/${sectorId}/personnel${buildQueryString({ page, per_page: perPage })}`,
  );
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
  const trimmed = query.trim();
  const isDni = trimmed && /^\d+$/.test(trimmed);
  const queryString = buildQueryString({
    estado: 'activo',
    page,
    per_page: perPage,
    dni: isDni ? trimmed : null,
    name: trimmed && !isDni ? trimmed : null,
    personnel_type_id: personnelTypeId,
  });
  return await apiRequest(`/api/personnel${queryString}`);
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
  return unwrapDataArray(await getPersonnelTypes());
}

/**
 * Obtiene el listado de residentes activos del hospital.
 * Si se recibe `residentTypeId`, evita volver a consultar `/api/personnel-types`.
 * @param {Object} [options={}]
 * @param {number|null} [options.residentTypeId=null]
 * @return {Promise<Array<{id: number, dni: string, first_name: string, last_name: string, personnel_type: Object, menu_type: Object}>>}
 */
export async function listActiveResidents({ residentTypeId = null } = {}) {
  let effectiveTypeId = residentTypeId;
  if (effectiveTypeId == null) {
    const types = await listPersonnelTypes();
    const residentType = types.find((t) => (t.name || '').toLowerCase() === 'residente');
    effectiveTypeId = residentType?.id ?? null;
  }

  const baseParams = {
    personnel_type_id: effectiveTypeId,
    estado: 'activo',
  };

  const items = await fetchAllPages((page) =>
    apiRequest(`/api/personnel${buildQueryString({ ...baseParams, page })}`),
  );

  return items.filter((p) => isResidentPerson(p, effectiveTypeId));
}

/**
 * Obtiene el detalle de una persona por ID.
 * @param {number} id
 */
export async function getPersonnel(id) {
  return await apiRequest(`/api/personnel/${id}`);
}

/**
 * Crea una ficha de personal (Personal Fijo).
 * @param {Object} payload { first_name, last_name, dni, personnel_type_id, sector_id, menu_type_id, is_active }
 */
export async function createPersonnel(payload) {
  return await apiRequest('/api/personnel', {
    method: 'POST',
    body: payload,
  });
}

/**
 * Actualiza los datos de una ficha de personal.
 * @param {number} id
 * @param {Object} payload { first_name, last_name, dni, personnel_type_id, sector_id, menu_type_id, is_active }
 */
export async function updatePersonnel(id, payload) {
  return await apiRequest(`/api/personnel/${id}`, {
    method: 'PUT',
    body: payload,
  });
}

/**
 * Elimina una ficha de personal (o la desactiva si tiene historial).
 * @param {number} id
 */
export async function deletePersonnel(id) {
  return await apiRequest(`/api/personnel/${id}`, {
    method: 'DELETE',
  });
}
