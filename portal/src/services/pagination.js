// Lector del envelope uniforme de listados API:
// { data: [...], pagination: { page, per_page, total, total_pages } }

/** Normaliza el envelope paginado de la API a camelCase. */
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

/** Concatena todas las páginas de un listado paginado. */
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

/** Devuelve un array desde un listado directo o desde `{ data: [...] }`. */
export function unwrapDataArray(payload) {
  if (Array.isArray(payload)) return payload;
  if (Array.isArray(payload?.data)) return payload.data;
  return [];
}
