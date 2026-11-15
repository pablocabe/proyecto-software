import { apiRequest } from './api';

export async function searchAuthorizedMeals(filters = {}) {
  const params = new URLSearchParams();

  if (filters.dni) params.set('dni', filters.dni);
  if (filters.nombre) params.set('nombre', filters.nombre);
  if (filters.name) params.set('nombre', filters.name);
  if (filters.sector_id) params.set('sector_id', filters.sector_id);
  if (filters.date) params.set('fecha', filters.date);
  if (filters.pending_only) params.set('pending_only', '1');

  const query = params.toString();
  return await apiRequest(`/api/authorized-meals${query ? `?${query}` : ''}`);
}
