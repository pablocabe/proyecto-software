import { apiRequest, buildQueryString } from '../../../services/api.js';

export function getRequestsSummary(params = {}) {
  return apiRequest(`/api/summaries/requests${buildQueryString(params)}`);
}

export function getAuthorizationsSummary(params = {}) {
  return apiRequest(`/api/summaries/authorizations${buildQueryString(params)}`);
}

export function getDeliveriesSummary(params = {}) {
  return apiRequest(`/api/summaries/deliveries${buildQueryString(params)}`);
}
