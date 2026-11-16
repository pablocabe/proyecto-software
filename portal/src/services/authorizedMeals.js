import { apiRequest, buildQueryString } from './api.js';

const MAX_SEARCH_PAGES = 20;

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
  const first = await searchAuthorizedMeals({ ...filters, page: 1 });
  const rows = [...(first?.data || [])];
  const totalPages = Number(first?.pagination?.total_pages) || 1;
  const lastPage = Math.min(totalPages, MAX_SEARCH_PAGES);

  for (let page = 2; page <= lastPage; page += 1) {
    const next = await searchAuthorizedMeals({ ...filters, page });
    rows.push(...(next?.data || []));
  }

  return rows;
}
