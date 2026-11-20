// Cliente HTTP con fetch (reemplaza axios): baseURL = VITE_API_URL, Bearer desde
// sessionStorage y ApiError + handlers de 401 y 503 en lugar de interceptors.
// El store de sesión solo dice cuándo guardar/borrar el token.
// Un 401 de una ruta ya autenticada cierra esa sesión. El login no: ahí el 401
// es email o contraseña incorrectos.
// Un 503 es el mantenimiento del resto de /api. No borra el token: la pantalla
// lo muestra y, al salir, la sesión sigue si el token sigue vigente.

/** Error HTTP tipado de la API (status, code, message, fields). */
export class ApiError extends Error {
  constructor(status, code, message, fields = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.fields = fields;
  }
}

const TOKEN_KEY = 'portal_access_token';
/** Tope para JSON; evita spinners eternos si la red se cuelga. */
const REQUEST_TIMEOUT_MS = 15_000;
/** CSV / blobs pueden tardar más que un JSON típico. */
const DOWNLOAD_TIMEOUT_MS = 60_000;

let onUnauthorized = null;
let onMaintenance = null;

/** Lee el access token JWT desde sessionStorage, o null si no hay. */
export function readAccessToken() {
  try {
    const value = sessionStorage.getItem(TOKEN_KEY);
    if (typeof value !== 'string' || value === '') {
      return null;
    }
    return value;
  } catch {
    return null;
  }
}

/** Arma el query string (`?a=1&b=2`); omite null, undefined y vacíos. */
export function buildQueryString(params = {}) {
  const query = new URLSearchParams();

  for (const [key, value] of Object.entries(params)) {
    if (value !== null && value !== undefined && value !== '') {
      query.set(key, String(value));
    }
  }

  const serialized = query.toString();
  return serialized ? `?${serialized}` : '';
}

/** Persiste el access token en sessionStorage. */
export function saveAccessToken(token) {
  sessionStorage.setItem(TOKEN_KEY, token);
}

/** Elimina el access token de sessionStorage. */
export function clearAccessToken() {
  try {
    sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    // Si el navegador bloquea el storage, el token no queda guardado.
  }
}

/** Registra el callback ante 401 (cierre de sesión / redirect al login). */
export function setUnauthorizedHandler(handler) {
  onUnauthorized = typeof handler === 'function' ? handler : null;
}

/** Registra el callback ante 503 (pantalla de mantenimiento). */
export function setMaintenanceHandler(handler) {
  onMaintenance = typeof handler === 'function' ? handler : null;
}

function authorizationHeaders() {
  const token = readAccessToken();
  if (typeof token !== 'string' || token === '') {
    return {};
  }
  return { Authorization: `Bearer ${token}` };
}

function isLoginRequest(path) {
  const normalized = path.startsWith('/') ? path : `/${path}`;
  return normalized === '/api/auth/login' || normalized === '/api/auth/google';
}

function baseUrl() {
  const configured = import.meta.env.VITE_API_URL;
  if (typeof configured !== 'string' || configured.trim() === '') {
    throw new ApiError(0, 'missing_api_url', 'Falta VITE_API_URL con la dirección de la API.');
  }
  return configured.trim().replace(/\/+$/, '');
}

function errorFromPayload(status, payload) {
  const body = payload && payload.error ? payload.error : {};
  const message =
    typeof body.message === 'string' && body.message.trim() !== ''
      ? body.message
      : 'No se pudo completar la operación.';
  return new ApiError(status, body.code || 'http_error', message, body.fields || null);
}

async function parseJsonSafe(response) {
  const text = await response.text();
  if (!text) {
    return null;
  }
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

async function executeFetch(path, options, timeoutMs = REQUEST_TIMEOUT_MS) {
  const url = `${baseUrl()}${path.startsWith('/') ? path : `/${path}`}`;
  let response;
  try {
    response = await fetch(url, {
      ...options,
      signal: AbortSignal.timeout(timeoutMs),
    });
  } catch (error) {
    const timedOut = error?.name === 'TimeoutError' || error?.name === 'AbortError';
    throw new ApiError(
      0,
      timedOut ? 'timeout' : 'network',
      timedOut
        ? 'La solicitud tardó demasiado. Intentá de nuevo.'
        : 'No se pudo conectar con el servidor. Intentá de nuevo en unos minutos.',
    );
  }

  if (!response.ok) {
    const payload = await parseJsonSafe(response);
    if (response.status === 401 && !isLoginRequest(path) && onUnauthorized) {
      onUnauthorized();
    }
    if (response.status === 503 && onMaintenance) {
      const body = payload && payload.error ? payload.error : {};
      const text = typeof body.message === 'string' ? body.message : '';
      onMaintenance(text);
    }
    throw errorFromPayload(response.status, payload);
  }

  return response;
}

/** Request JSON autenticado contra la API. */
export async function apiRequest(path, { method = 'GET', body } = {}) {
  const headers = { Accept: 'application/json', ...authorizationHeaders() };
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }

  const response = await executeFetch(path, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  return await parseJsonSafe(response);
}

/** Descarga un archivo (CSV/blob) y dispara el save del navegador. */
export async function apiDownload(path, defaultFilename = 'descarga.csv') {
  const response = await executeFetch(
    path,
    {
      method: 'GET',
      headers: authorizationHeaders(),
    },
    DOWNLOAD_TIMEOUT_MS,
  );

  const blob = await response.blob();
  const downloadUrl = window.URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = downloadUrl;
  anchor.download = defaultFilename;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  window.URL.revokeObjectURL(downloadUrl);
}
