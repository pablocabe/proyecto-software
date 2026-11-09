// Servicio para interactuar con los endpoints de Cupos (/api/quotas) y menús (/api/menu-types).
import { apiRequest } from './api.js';

/**
 * Serializa de forma segura un objeto a query string descartando valores vacíos o nulos.
 * @param {Record<string, any>} params
 * @return {string}
 */
function buildQueryString(params = {}) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== null && value !== undefined && value !== '') {
      query.set(key, String(value));
    }
  }
  const serialized = query.toString();
  return serialized ? `?${serialized}` : '';
}

/**
 * Lista cupos con filtros opcionales (sector, tipo de comida) y paginación.
 * @param {Object} [filters={}]
 * @param {number} [filters.sectorId] - Filtrar por ID de sector.
 * @param {number} [filters.mealTypeId] - Filtrar por tipo de comida (1: Desayuno, 2: Almuerzo, etc.).
 * @param {number} [filters.page=1]
 * @param {number} [filters.perPage=25]
 * @return {Promise<{data: Array<{id: number, sector_id: number, meal_type_id: number, amount: number}>, pagination?: Object}>}
 */
export async function listQuotas(filters = {}) {
  const params = {
    sector_id: filters.sectorId || filters.sector_id,
    meal_type_id: filters.mealTypeId || filters.meal_type_id,
    page: filters.page,
    per_page: filters.perPage || filters.per_page,
  };

  return await apiRequest(`/api/quotas${buildQueryString(params)}`);
}

/**
 * Obtiene el detalle de un cupo por su ID.
 * @param {number|string} quotaId
 * @return {Promise<Object>}
 */
export async function getQuota(quotaId) {
  if (!quotaId) {
    throw new Error('El ID de cupo es requerido.');
  }
  return await apiRequest(`/api/quotas/${quotaId}`);
}

/**
 * Crea un nuevo cupo para un sector y tipo de comida.
 * @param {Object} payload
 * @param {number} payload.sectorId - ID del sector.
 * @param {number} payload.mealTypeId - ID del tipo de comida (1: Desayuno, 2: Almuerzo, 3: Merienda, 4: Cena).
 * @param {number} payload.amount - Cantidad máxima de comensales regulares (> 0).
 * @return {Promise<Object>} Cupo creado.
 */
export async function createQuota({ sectorId, mealTypeId, amount }) {
  const body = {
    sector_id: Number(sectorId),
    meal_type_id: Number(mealTypeId),
    amount: Number(amount),
  };

  return await apiRequest('/api/quotas', {
    method: 'POST',
    body,
  });
}

/**
 * Modifica la cantidad de comensales de un cupo existente.
 * @param {number|string} quotaId
 * @param {Object} payload
 * @param {number} payload.sectorId
 * @param {number} payload.mealTypeId
 * @param {number} payload.amount
 * @return {Promise<Object>} Cupo modificado.
 */
export async function updateQuota(quotaId, { sectorId, mealTypeId, amount }) {
  if (!quotaId) {
    throw new Error('El ID de cupo es requerido.');
  }

  const body = {
    sector_id: Number(sectorId),
    meal_type_id: Number(mealTypeId),
    amount: Number(amount),
  };

  return await apiRequest(`/api/quotas/${quotaId}`, {
    method: 'PUT',
    body,
  });
}

/**
 * Elimina un cupo existente.
 * @param {number|string} quotaId
 * @return {Promise<void>}
 */
export async function deleteQuota(quotaId) {
  if (!quotaId) {
    throw new Error('El ID de cupo es requerido.');
  }

  return await apiRequest(`/api/quotas/${quotaId}`, {
    method: 'DELETE',
  });
}

/**
 * Obtiene los cupos del sector del Jefe autenticado.
 * La API ya filtra automáticamente por el sector del actor.
 */
export async function getSectorQuotas() {
  return await apiRequest('/api/quotas');
}

/**
 * Consulta el catálogo de tipos de menú predefinidos.
 */
export async function getMenuTypes() {
  return await apiRequest('/api/menu-types');
}
