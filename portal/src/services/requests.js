// Servicio para interactuar con los endpoints de Pedidos (/api/requests).
// Utiliza apiRequest de services/api.js para incluir automáticamente el token Bearer.

import { apiRequest, buildQueryString } from './api.js';

/**
 * Crea uno o varios pedidos (diario, semanal, mensual).
 * payload: { periodicity, date/start_date, end_date, excluded_dates, meal_data }
 */
export async function createOrders(payload) {
  return await apiRequest('/api/requests', {
    method: 'POST',
    body: payload,
  });
}

/**
 * Obtiene el detalle de un pedido por ID.
 * Retorna las viandas pedidas, autorizadas (si las hay) y motivo de rechazo.
 */
export async function getOrder(orderId) {
  return await apiRequest(`/api/requests/${orderId}`);
}

/**
 * Modifica un pedido existente (solo en estado Confirmado y antes del corte).
 */
export async function updateOrder(orderId, payload) {
  return await apiRequest(`/api/requests/${orderId}`, {
    method: 'PUT',
    body: payload,
  });
}

/**
 * Elimina un pedido (solo en estado Confirmado y antes del corte).
 */
export async function deleteOrder(orderId) {
  return await apiRequest(`/api/requests/${orderId}`, {
    method: 'DELETE',
  });
}

/**
 * Lista pedidos con filtros para el historial (rango, estado, paginación).
 */
export async function listOrders(params = {}) {
  return await apiRequest(`/api/requests${buildQueryString(params)}`);
}
