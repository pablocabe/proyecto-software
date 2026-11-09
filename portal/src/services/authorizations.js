// Servicio para la gestión de Autorizaciones de Pedidos (Servicio de Alimentación).
// Consume los endpoints expuestos en /api/authorizations, /api/authorization-dates,
// /api/resident-lunches y /api/authorized-meals.

import { apiRequest, readAccessToken } from './api.js';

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
 * Lista pedidos pendientes o autorizados con filtros multicriterio y paginación.
 * @param {Object} filters
 * @param {string} [filters.startDate] - Fecha inicial en formato YYYY-MM-DD.
 * @param {string} [filters.endDate] - Fecha final en formato YYYY-MM-DD.
 * @param {number} [filters.sectorId] - ID del sector.
 * @param {number} [filters.mealTypeId] - ID del tipo de comida (1: Desayuno, 2: Almuerzo, etc.).
 * @param {number} [filters.menuTypeId] - ID del tipo de menú (1: General, 2: Veg, etc.).
 * @param {string} [filters.condition] - 'regular' o 'excepcion'.
 * @param {string} [filters.status] - 'confirmado' (pendiente), 'autorizado' o 'rechazado'.
 * @param {number} [filters.page=1] - Número de página.
 * @param {number} [filters.perPage=25] - Registros por página.
 * @return {Promise<{data: Array, pagination: Object}>}
 */
export async function listAuthorizations(filters = {}) {
  const params = {
    start_date: filters.startDate || filters.start_date,
    end_date: filters.endDate || filters.end_date,
    sector_id: filters.sectorId || filters.sector_id,
    meal_type_id: filters.mealTypeId || filters.meal_type_id,
    menu_type_id: filters.menuTypeId || filters.menu_type_id,
    condition: filters.condition,
    status: filters.status,
    page: filters.page,
    per_page: filters.perPage || filters.per_page,
  };

  return await apiRequest(`/api/authorizations${buildQueryString(params)}`);
}

/**
 * Consulta las fechas del rango que tienen pedidos registrados y el conteo de pendientes.
 * Permite evitar calendarios vacíos y orientar al usuario a días con actividad.
 * @param {Object} options
 * @param {string} options.startDate - Fecha inicial YYYY-MM-DD.
 * @param {string} options.endDate - Fecha final YYYY-MM-DD.
 * @param {number} [options.sectorId] - Opcional para filtrar por sector.
 * @return {Promise<{data: Array<{date: string, total_orders: number, pending_count: number}>}>}
 */
export async function getAuthorizationDates({ startDate, endDate, sectorId } = {}) {
  const params = {
    start_date: startDate,
    end_date: endDate,
    sector_id: sectorId,
  };

  return await apiRequest(`/api/authorization-dates${buildQueryString(params)}`);
}

/**
 * Obtiene el detalle completo y nominado de un pedido para su revisión y autorización.
 * Discrimina cantidades pedidas y autorizadas, y lista cada persona con su vianda.
 * @param {number|string} requestId - ID del pedido (order_id).
 * @return {Promise<Object>} Detalle del pedido, viandas nominadas y metadatos.
 */
export async function getAuthorizationDetail(requestId) {
  if (!requestId) {
    throw new Error('El ID de pedido es requerido.');
  }
  return await apiRequest(`/api/authorizations/${requestId}`);
}

/**
 * Autoriza de manera nominada las solicitudes de un pedido.
 * Soporta control de concurrencia optimista vía `updated_at`.
 * @param {number|string} requestId - ID del pedido.
 * @param {Object} payload
 * @param {Array<{request_detail_id: number, is_authorized?: boolean, status?: string}>} payload.authorizations - Lista de decisiones.
 * @param {string} [payload.updatedAt] - Marca de tiempo ISO del pedido para detectar conflictos (409).
 * @return {Promise<Object>} Pedido actualizado y totales consolidados.
 */
export async function authorizeOrder(requestId, { authorizations, updatedAt } = {}) {
  if (!requestId) {
    throw new Error('El ID de pedido es requerido.');
  }
  if (!Array.isArray(authorizations) || authorizations.length === 0) {
    throw new Error('Debe proporcionar al menos una vianda a autorizar.');
  }

  // Normalizar payload compatible con OrderAuthorizationDTO
  const body = {
    authorizations: authorizations.map((item) => ({
      request_detail_id: item.request_detail_id || item.requestDetailId || item.id,
      is_authorized: item.is_authorized ?? item.isAuthorized,
      status: item.status,
    })),
    updated_at: updatedAt || null,
  };

  return await apiRequest(`/api/authorizations/${requestId}`, {
    method: 'PUT',
    body,
  });
}

/**
 * Rechaza completamente un pedido indicando obligatoriamente el motivo para auditoría.
 * @param {number|string} requestId - ID del pedido.
 * @param {string} reason - Motivo justificado del rechazo (1 a 500 caracteres).
 * @return {Promise<Object>} Pedido en estado rechazado con su historial.
 */
export async function rejectOrder(requestId, reason) {
  if (!requestId) {
    throw new Error('El ID de pedido es requerido.');
  }
  const cleanReason = typeof reason === 'string' ? reason.trim() : '';
  if (!cleanReason) {
    throw new Error('El motivo de rechazo es obligatorio.');
  }

  return await apiRequest(`/api/authorizations/${requestId}/reject`, {
    method: 'POST',
    body: { reason: cleanReason },
  });
}

/**
 * Genera automáticamente los almuerzos ya autorizados de los residentes activos para un período.
 * @param {Object} options
 * @param {string} options.startDate - Fecha inicial YYYY-MM-DD.
 * @param {string} [options.endDate] - Fecha final YYYY-MM-DD (si se omite, usa startDate).
 * @param {number[]} [options.excludedPersonIds=[]] - IDs de residentes a excluir puntualmente.
 * @return {Promise<{message: string, created_orders: number, total_lunches: number}>}
 */
export async function generateResidentLunches({ startDate, endDate, excludedPersonIds = [] } = {}) {
  if (!startDate) {
    throw new Error('La fecha inicial es requerida.');
  }

  const body = {
    start_date: startDate,
    end_date: endDate || startDate,
    excluded_person_ids: excludedPersonIds,
  };

  return await apiRequest('/api/resident-lunches', {
    method: 'POST',
    body,
  });
}

/**
 * Descarga el archivo CSV de comidas autorizadas para el rango seleccionado.
 * Realiza la petición autenticada vía fetch blob para forzar la descarga en el navegador.
 * @param {Object} filters
 * @param {string} filters.startDate - Requerido YYYY-MM-DD.
 * @param {string} filters.endDate - Requerido YYYY-MM-DD.
 * @param {number} [filters.sectorId] - Opcional.
 * @param {number} [filters.mealTypeId] - Opcional.
 * @param {string} [filters.filename='comidas-autorizadas.csv']
 * @return {Promise<void>}
 */
export async function downloadAuthorizedMealsCsv({
  startDate,
  endDate,
  sectorId,
  mealTypeId,
  menuTypeId,
  condition,
  status,
  filename = 'comidas-autorizadas.csv',
} = {}) {
  if (!startDate || !endDate) {
    throw new Error('El rango de fechas es obligatorio para exportar.');
  }

  const params = {
    formato: 'csv',
    start_date: startDate,
    end_date: endDate,
    sector_id: sectorId,
    meal_type_id: mealTypeId,
    menu_type_id: menuTypeId,
    condition,
    status,
  };

  const token = readAccessToken();
  const configuredUrl = import.meta.env.VITE_API_URL || '';
  const baseUrl = configuredUrl.replace(/\/+$/, '');
  const url = `${baseUrl}/api/authorized-meals${buildQueryString(params)}`;

  const response = await fetch(url, {
    method: 'GET',
    headers: {
      Authorization: token ? `Bearer ${token}` : '',
    },
  });

  if (!response.ok) {
    throw new Error('No se pudo descargar el archivo CSV.');
  }

  const blob = await response.blob();
  const downloadUrl = window.URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = downloadUrl;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  window.URL.revokeObjectURL(downloadUrl);
}

/**
 * Descarga el archivo CSV de resumen con totales por sector, detallando viandas por comida y tipo de menú.
 * Consume GET /api/summaries/authorizations?formato=csv.
 * @param {Object} filters
 * @param {string} filters.startDate - Requerido YYYY-MM-DD.
 * @param {string} filters.endDate - Requerido YYYY-MM-DD.
 * @param {number} [filters.sectorId] - Opcional.
 * @param {string} [filters.filename='resumen-totales-autorizaciones.csv']
 * @return {Promise<void>}
 */
export async function downloadAuthorizationsSummaryCsv({
  startDate,
  endDate,
  sectorId,
  mealTypeId,
  menuTypeId,
  condition,
  status,
  filename = 'resumen-totales-autorizaciones.csv',
} = {}) {
  if (!startDate || !endDate) {
    throw new Error('El rango de fechas es obligatorio para exportar.');
  }

  const params = {
    formato: 'csv',
    fecha_desde: startDate,
    fecha_hasta: endDate,
    sector_id: sectorId,
    meal_type_id: mealTypeId,
    menu_type_id: menuTypeId,
    condicion: condition,
    estado: status,
  };

  const token = readAccessToken();
  const configuredUrl = import.meta.env.VITE_API_URL || '';
  const baseUrl = configuredUrl.replace(/\/+$/, '');
  const url = `${baseUrl}/api/summaries/authorizations${buildQueryString(params)}`;

  const response = await fetch(url, {
    method: 'GET',
    headers: {
      Authorization: token ? `Bearer ${token}` : '',
    },
  });

  if (!response.ok) {
    throw new Error('No se pudo descargar el resumen CSV.');
  }

  const blob = await response.blob();
  const downloadUrl = window.URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = downloadUrl;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  window.URL.revokeObjectURL(downloadUrl);
}
