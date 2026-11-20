// Búsqueda de comidas autorizadas para el kiosco (/api/authorized-meals).
import { apiRequest, buildQueryString } from './api.js';
import { fetchAllPages } from './pagination.js';

const MAX_SEARCH_PAGES = 20;

/** Busca viandas autorizadas (DNI, nombre, sector, fecha, pendientes). */
export async function searchAuthorizedMeals(filters = {}) {
  return apiRequest(
    `/api/authorized-meals${buildQueryString({
      dni: filters.dni,
      nombre: filters.nombre || filters.name,
      sector_id: filters.sector_id,
      fecha: filters.date,
      pending_only: filters.pending_only ? 1 : null,
      page: filters.page,
    })}`,
  );
}

/** Concatena páginas (tope de Ajustes ~25 filas). Para nombre/sector en el kiosco. */
export async function searchAllAuthorizedMeals(filters = {}) {
  return fetchAllPages((page) => searchAuthorizedMeals({ ...filters, page }), {
    maxPages: MAX_SEARCH_PAGES,
  });
}
