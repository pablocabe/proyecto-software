import { apiRequest } from './api';

export async function createDelivery(payload) {
  return apiRequest('/api/deliveries', {
    method: 'POST',
    body: payload,
  });
}

export async function getTurnDeliveries(date, mealTypeId, page = 1) {
  return apiRequest(`/api/deliveries?date=${date}&meal_type_id=${mealTypeId}&page=${page}`);
}

export async function getDeliveriesSummary(date) {
  return apiRequest(`/api/deliveries/summary?date=${date}`);
}
