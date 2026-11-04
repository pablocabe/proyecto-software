// Servicios para consultar el personal del sector y buscar residentes.

import { apiRequest } from './api.js';

/**
 * Lista el personal activo perteneciente al sector del Jefe.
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
