
import { apiRequest } from '../../../services/api';

function buildQuery(params = {}) {
  const query = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (value !== null && value !== undefined && value !== '') {
      query.append(key, value);
    }
  });

  return query.toString();
}

export function getRequestsSummary(params = {}) {
  const query = buildQuery(params);
  return apiRequest(`/api/summaries/requests${query ? `?${query}` : ''}`);
}

export function getAuthorizationsSummary(params = {}) {
  const query = buildQuery(params);
  return apiRequest(`/api/summaries/authorizations${query ? `?${query}` : ''}`);
}

export function getDeliveriesSummary(params = {}) {
  const query = buildQuery(params);
  return apiRequest(`/api/summaries/deliveries${query ? `?${query}` : ''}`);
}
