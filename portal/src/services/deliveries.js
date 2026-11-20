// Servicio de entregas del kiosco (/api/deliveries).
import { apiRequest, buildQueryString } from './api.js';

/** Registra la entrega de una vianda autorizada. */
export async function createDelivery(payload) {
  return apiRequest('/api/deliveries', {
    method: 'POST',
    body: payload,
  });
}

/** Lista entregas del turno (fecha + tipo de comida), paginado. */
export async function getTurnDeliveries(date, mealTypeId, page = 1) {
  return apiRequest(
    `/api/deliveries${buildQueryString({
      date,
      meal_type_id: mealTypeId,
      page,
    })}`,
  );
}

/** Totales del día para el panel lateral del kiosco. */
export async function getDeliveriesSummary(date) {
  return apiRequest(`/api/deliveries/summary${buildQueryString({ date })}`);
}
