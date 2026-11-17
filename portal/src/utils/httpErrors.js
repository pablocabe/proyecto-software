// Si la API no manda message, api.js pone un genérico. Acá lo afinamos por status.
// Red (status 0) y 5xx: mensaje + reintento en listados (enunciado / http-map).

const GENERIC = 'No se pudo completar la operación.';

const BY_STATUS = {
  403: 'No tenés permiso para realizar esa operación.',
  404: 'El recurso no existe o fue eliminado.',
  500: 'Ocurrió un error en el servidor. Intentá de nuevo en unos minutos.',
};

/** Red (ApiError status 0) o 500/502/504. No incluye 503 (mantenimiento). */
export function isRetryableApiError(error) {
  const status = error?.status;
  return status === 0 || status === 500 || status === 502 || status === 504;
}

/** @param {unknown} error @param {string} [fallback] */
export function messageForApiError(error, fallback = GENERIC) {
  const msg = typeof error?.message === 'string' ? error.message.trim() : '';
  if (msg && msg !== GENERIC) return msg;

  const status = error?.status;
  if (status === 403 || status === 404) return BY_STATUS[status];
  // status 0 (red) ya trae mensaje desde api.js; si falta, mismo genérico que 5xx
  if (status === 0 || status === 500 || status === 502 || status === 504) {
    return BY_STATUS[500];
  }

  return msg || fallback;
}
