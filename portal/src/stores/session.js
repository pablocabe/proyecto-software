// Sesión del portal. El usuario vive acá. El token lo guarda api.js en sessionStorage.
// Login, GET /api/auth/me y logout pasan por apiRequest.

import { defineStore } from 'pinia';
import { ref } from 'vue';

import {
  ApiError,
  apiRequest,
  clearAccessToken,
  readAccessToken,
  saveAccessToken,
} from '../services/api.js';

export const useSessionStore = defineStore('session', () => {
  const user = ref(null);

  function clearLocal() {
    clearAccessToken();
    user.value = null;
    if (typeof window !== 'undefined' && window.google?.accounts?.id) {
      try {
        window.google.accounts.id.disableAutoSelect();
      } catch {
        // Si GIS no está listo o falla, la sesión local se limpia igual.
      }
    }
  }

  async function login(email, password) {
    const payload = await apiRequest('/api/auth/login', {
      method: 'POST',
      body: { email, password },
    });
    const accessToken =
      payload && typeof payload.access_token === 'string' ? payload.access_token : '';
    if (accessToken === '') {
      throw new ApiError(0, 'missing_token', 'La API no devolvió un token.');
    }
    saveAccessToken(accessToken);
    try {
      user.value = await apiRequest('/api/auth/me');
    } catch (error) {
      clearLocal();
      throw error;
    }
    return user.value;
  }

  async function loginWithGoogle(idToken) {
    const payload = await apiRequest('/api/auth/google', {
      method: 'POST',
      body: { id_token: idToken },
    });
    const accessToken =
      payload && typeof payload.access_token === 'string' ? payload.access_token : '';
    if (accessToken === '') {
      throw new ApiError(0, 'missing_token', 'La API no devolvió un token.');
    }
    saveAccessToken(accessToken);
    try {
      user.value = await apiRequest('/api/auth/me');
    } catch (error) {
      clearLocal();
      throw error;
    }
    return user.value;
  }

  async function logout() {
    try {
      if (readAccessToken() !== null) {
        await apiRequest('/api/auth/logout', { method: 'POST' });
      }
    } catch {
      // La sesión local se cierra igual. Sin el token el portal deja de mandarlo.
    }
    clearLocal();
  }

  async function restore() {
    if (readAccessToken() === null) {
      user.value = null;
      return;
    }
    try {
      user.value = await apiRequest('/api/auth/me');
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        clearLocal();
        return;
      }
      throw error;
    }
  }

  return { user, login, loginWithGoogle, logout, restore, clearLocal };
});
