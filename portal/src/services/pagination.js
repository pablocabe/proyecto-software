// Lector del envelope uniforme de listados API:
// { data: [...], pagination: { page, per_page, total, total_pages } }

export function readPaginated(payload) {
  const pagination = payload?.pagination ?? {};
  return {
    items: payload?.data ?? [],
    page: pagination.page,
    perPage: pagination.per_page,
    total: pagination.total,
    totalPages: pagination.total_pages,
  };
}

/**
 * Concatena todas las páginas de un listado paginado.
 * @param {(page: number) => Promise<unknown>} fetchPage - pide la página N y devuelve el envelope API.
 * @param {{ maxPages?: number }} [options]
 * @return {Promise<Array>}
 */
export async function fetchAllPages(fetchPage, { maxPages } = {}) {
  const first = readPaginated(await fetchPage(1));
  const items = [...first.items];
  const totalPages = first.totalPages || 1;
  const lastPage = maxPages != null ? Math.min(totalPages, maxPages) : totalPages;

  for (let page = 2; page <= lastPage; page += 1) {
    const next = readPaginated(await fetchPage(page));
    items.push(...next.items);
  }

  return items;
}

/**
 * Normaliza respuestas de catálogo o listado que pueden venir como array directo o en `{ data: [...] }`.
 * @param {unknown} payload
 * @return {Array}
 */
export function unwrapDataArray(payload) {
  if (Array.isArray(payload)) return payload;
  if (Array.isArray(payload?.data)) return payload.data;
  return [];
}
