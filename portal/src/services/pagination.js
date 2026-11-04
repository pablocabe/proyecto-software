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
