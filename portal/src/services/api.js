// Cliente HTTP. La URL base sale de VITE_API_URL (origen de Flask).
// El access token se guarda en este archivo, en sessionStorage, porque cada
// llamada lo lee para mandar Authorization: Bearer. El store de sesión solo
// dice cuándo guardarlo y cuándo borrarlo.
// Un 401 de una ruta ya autenticada cierra esa sesión. El login no: ahí el 401
// es email o contraseña incorrectos.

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

let onUnauthorized = null;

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

export function saveAccessToken(token) {
  sessionStorage.setItem(TOKEN_KEY, token);
}

export function clearAccessToken() {
  try {
    sessionStorage.removeItem(TOKEN_KEY);
  } catch {
    // Si el navegador bloquea el storage, el token no queda guardado.
  }
}

export function setUnauthorizedHandler(handler) {
  onUnauthorized = typeof handler === 'function' ? handler : null;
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

export async function apiRequest(path, { method = 'GET', body } = {}) {
  const headers = { Accept: 'application/json', ...authorizationHeaders() };
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }

  const url = `${baseUrl()}${path.startsWith('/') ? path : `/${path}`}`;
  let response;
  try {
    response = await fetch(url, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(
      0,
      'network',
      'No se pudo conectar con el servidor. Intentá de nuevo en unos minutos.',
    );
  }

  const text = await response.text();
  let payload = null;
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = null;
    }
  }
  if (!response.ok) {
    if (response.status === 401 && !isLoginRequest(path) && onUnauthorized) {
      onUnauthorized();
    }
    throw errorFromPayload(response.status, payload);
  }
  return payload;
}
