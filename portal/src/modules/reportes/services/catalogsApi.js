import { apiRequest } from '../../../services/api.js';

export async function getMealTypes() {
  const response = await apiRequest('/api/meal-types');
  return Array.isArray(response) ? response : response.data || [];
}
