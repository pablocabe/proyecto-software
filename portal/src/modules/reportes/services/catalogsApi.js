import { apiRequest } from '../../../services/api.js';
import { unwrapDataArray } from '../../../services/pagination.js';

export async function getMealTypes() {
  return unwrapDataArray(await apiRequest('/api/meal-types'));
}
