// Comidas autorizadas (/api/authorized-meals): búsqueda del kiosco y export CSV.
import { apiDownload, apiRequest, buildQueryString } from './api.js';
import { fetchAllPages } from './pagination.js';

const MAX_SEARCH_PAGES = 20;

/** Busca viandas autorizadas (DNI, nombre, sector, fecha, pendientes). */
export async function searchAuthorizedMeals(filters = {}) {
  return apiRequest(
    `/api/authorized-meals${buildQueryString({
      dni: filters.dni,
      nombre: filters.nombre,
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

/**
 * Descarga el CSV de comidas autorizadas para el rango seleccionado.
 * @param {Object} filters
 * @param {string} filters.startDate - YYYY-MM-DD.
 * @param {string} filters.endDate - YYYY-MM-DD.
 * @param {string} [filters.filename='comidas-autorizadas.csv']
 */
export async function downloadAuthorizedMealsCsv({
  filename = 'comidas-autorizadas.csv',
  startDate,
  endDate,
  sectorId,
  mealTypeId,
  menuTypeId,
  condition,
  status,
} = {}) {
  if (!startDate || !endDate) {
    throw new Error('El rango de fechas es obligatorio para exportar.');
  }

  const query = buildQueryString({
    formato: 'csv',
    start_date: startDate,
    end_date: endDate,
    sector_id: sectorId,
    meal_type_id: mealTypeId,
    menu_type_id: menuTypeId,
    condition,
    status,
  });

  await apiDownload(`/api/authorized-meals${query}`, filename);
}
