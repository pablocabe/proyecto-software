import { apiRequest, buildQueryString } from './api.js';

export async function createDelivery(payload) {
  return apiRequest('/api/deliveries', {
    method: 'POST',
    body: payload,
  });
}

export async function getTurnDeliveries(date, mealTypeId, page = 1) {
  return apiRequest(
    `/api/deliveries${buildQueryString({
      date,
      meal_type_id: mealTypeId,
      page,
    })}`,
  );
}

export async function getDeliveriesSummary(date) {
  return apiRequest(`/api/deliveries/summary${buildQueryString({ date })}`);
}
