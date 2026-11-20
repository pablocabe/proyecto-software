// GET /api/health no pide token y sigue en 200 durante el mantenimiento.
// No usa apiRequest: un fallo no debe abrir el mantenimiento ni cerrar la sesión.

/** Ping de disponibilidad de la API. True solo si responde `{ status: 'ok' }`. */
export async function checkHealth() {
  const configured = import.meta.env.VITE_API_URL;
  const base = typeof configured === 'string' ? configured.trim().replace(/\/+$/, '') : '';
  if (base === '') {
    return false;
  }

  try {
    const response = await fetch(`${base}/api/health`, {
      signal: AbortSignal.timeout(5000),
    });
    const body = await response.json();
    return response.ok && body?.status === 'ok';
  } catch {
    return false;
  }
}
