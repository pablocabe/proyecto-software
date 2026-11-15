import { apiRequest, buildQueryString } from './api.js';

export async function searchAuthorizedMeals(filters = {}) {
  return apiRequest(
    `/api/authorized-meals${buildQueryString({
      dni: filters.dni,
      nombre: filters.nombre || filters.name,
      sector_id: filters.sector_id,
      fecha: filters.date,
      pending_only: filters.pending_only ? 1 : null,
    })}`,
  );
}
