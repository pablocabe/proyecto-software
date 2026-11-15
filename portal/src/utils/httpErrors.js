// Si la API no manda message, api.js pone un genérico. Acá lo afinamos por status.

const GENERIC = 'No se pudo completar la operación.';

const BY_STATUS = {
  403: 'No tenés permiso para realizar esa operación.',
  404: 'El recurso no existe o fue eliminado.',
  500: 'Ocurrió un error en el servidor. Intentá de nuevo en unos minutos.',
};

/** @param {unknown} error @param {string} [fallback] */
export function messageForApiError(error, fallback = GENERIC) {
  const msg = typeof error?.message === 'string' ? error.message.trim() : '';
  if (msg && msg !== GENERIC) return msg;

  const status = error?.status;
  if (status === 403 || status === 404) return BY_STATUS[status];
  if (status === 500 || status === 502 || status === 504) return BY_STATUS[500];

  return msg || fallback;
}
