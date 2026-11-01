<!--
  Formulario de email y contraseña de la ruta "/".
  El store guarda el token y completa la sesión con GET /api/auth/me.
-->

<script setup>
import { computed, onMounted, ref } from 'vue';

import { ApiError } from '../services/api.js';
import { useSessionStore } from '../stores/session.js';

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

const session = useSessionStore();

const email = ref('');
const password = ref('');
const fieldErrors = ref({ email: '', password: '' });
const notice = ref('');
const pending = ref(false);

const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID || '';

const signedInLabel = computed(() => {
  const current = session.user;
  if (!current) {
    return 'Ingresaste.';
  }
  const name = [current.first_name, current.last_name]
    .filter((part) => typeof part === 'string' && part.trim() !== '')
    .join(' ');
  return name !== '' ? `Ingresaste como ${name}.` : 'Ingresaste.';
});

function validate() {
  const errors = { email: '', password: '' };
  const trimmed = email.value.trim();
  if (trimmed === '') {
    errors.email = 'Ingresá un email.';
  } else if (!EMAIL_PATTERN.test(trimmed)) {
    errors.email = 'Ingresá un email válido.';
  }
  if (password.value === '') {
    errors.password = 'Ingresá la contraseña.';
  }
  return errors;
}

async function submit() {
  notice.value = '';
  const errors = validate();
  fieldErrors.value = errors;
  if (errors.email !== '' || errors.password !== '') {
    return;
  }
  pending.value = true;
  try {
    await session.login(email.value.trim(), password.value);
    password.value = '';
  } catch (error) {
    notice.value = error instanceof ApiError ? error.message : 'No se pudo iniciar sesión.';
  } finally {
    pending.value = false;
  }
}

async function signOut() {
  pending.value = true;
  try {
    await session.logout();
    password.value = '';
    notice.value = '';
  } finally {
    pending.value = false;
  }
}

function initGoogleSignIn() {
  if (!googleClientId) {
    return;
  }

  const render = () => {
    if (!window.google?.accounts?.id) {
      return;
    }
    window.google.accounts.id.initialize({
      client_id: googleClientId,
      callback: handleGoogleCallback,
    });
    const container = document.getElementById('googleSignInBtn');
    if (container) {
      window.google.accounts.id.renderButton(container, {
        theme: 'outline',
        size: 'large',
        text: 'signin_with',
        shape: 'rectangular',
        width: 384,
      });
    }
  };

  if (window.google?.accounts?.id) {
    render();
  } else {
    let attempts = 0;
    const interval = setInterval(() => {
      attempts++;
      if (window.google?.accounts?.id) {
        clearInterval(interval);
        render();
      } else if (attempts > 20) {
        clearInterval(interval);
      }
    }, 250);
  }
}

function handleCustomGoogleClick() {
  const token = window.prompt(
    'VITE_GOOGLE_CLIENT_ID no está configurado en portal/.env.\n\n' +
    'Si tenés un ID Token de Google para probar el endpoint POST /api/auth/google, pegalo acá:'
  );
  if (token && token.trim() !== '') {
    handleGoogleCallback({ credential: token.trim() });
  } else {
    notice.value = 'Para usar el login real de Google, configurá VITE_GOOGLE_CLIENT_ID en portal/.env con tu Client ID de Google Cloud Console.';
  }
}

async function handleGoogleCallback(response) {
  if (!response || !response.credential) {
    notice.value = 'No se recibió la credencial de Google.';
    return;
  }
  pending.value = true;
  notice.value = '';
  try {
    await session.loginWithGoogle(response.credential);
  } catch (error) {
    notice.value =
      error instanceof ApiError ? error.message : 'No se pudo iniciar sesión con Google.';
  } finally {
    pending.value = false;
  }
}

onMounted(() => {
  initGoogleSignIn();
});
</script>

<template>
  <main class="screen">
    <div v-if="session.user" class="panel">
      <h1>Ingresar</h1>
      <p class="notice" role="status">{{ signedInLabel }}</p>
      <button type="button" :disabled="pending" @click="signOut">Cerrar sesión</button>
    </div>
    <form v-else class="panel" novalidate @submit.prevent="submit">
      <h1>Ingresar</h1>
      <p v-if="notice" class="notice" role="alert">{{ notice }}</p>
      <label>
        Email
        <input
          v-model="email"
          type="email"
          name="email"
          autocomplete="username"
          :disabled="pending"
        />
        <span v-if="fieldErrors.email" class="field-error">{{ fieldErrors.email }}</span>
      </label>
      <label>
        Contraseña
        <input
          v-model="password"
          type="password"
          name="password"
          autocomplete="current-password"
          :disabled="pending"
        />
        <span v-if="fieldErrors.password" class="field-error">{{ fieldErrors.password }}</span>
      </label>
      <button type="submit" :disabled="pending">Ingresar</button>

      <div class="google-section">
        <div class="divider">
          <span>o</span>
        </div>
        <div v-if="googleClientId" id="googleSignInBtn" class="google-btn-container"></div>
        <button
          v-else
          type="button"
          class="google-custom-btn"
          :disabled="pending"
          @click="handleCustomGoogleClick"
        >
          <svg class="google-icon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
            <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
            <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
            <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"/>
            <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"/>
          </svg>
          <span>Iniciar sesión con Google</span>
        </button>
      </div>
    </form>
  </main>
</template>

<style scoped>
.screen {
  box-sizing: border-box;
  min-height: 100vh;
  margin: 0;
  padding: 1.5rem;
  display: grid;
  place-items: center;
  background: var(--bg);
  color: var(--fg);
}

.panel {
  box-sizing: border-box;
  width: 100%;
  max-width: 24rem;
}

h1 {
  margin: 0 0 1rem;
  font-size: 1.5rem;
  font-weight: 650;
}

.notice {
  margin: 0 0 1rem;
  line-height: 1.5;
}

label {
  display: block;
  margin-top: 1rem;
  font-size: 0.95rem;
}

input {
  box-sizing: border-box;
  display: block;
  width: 100%;
  margin-top: 0.35rem;
  min-height: 48px;
  padding: 0.5rem 0.75rem;
  border: 1px solid var(--border);
  border-radius: 0.25rem;
  background: var(--surface);
  color: inherit;
  font: inherit;
}

.field-error {
  display: block;
  margin-top: 0.35rem;
  color: var(--danger);
  line-height: 1.4;
}

button {
  margin-top: 1.5rem;
  min-width: 8rem;
  min-height: 48px;
  padding: 0.5rem 1rem;
  border: 0;
  border-radius: 0.25rem;
  background: var(--accent);
  color: var(--on-accent);
  font: inherit;
  cursor: pointer;
}

button:hover:not(:disabled) {
  background: var(--accent-hover);
}

button:disabled {
  opacity: 0.6;
  cursor: default;
}

.google-section {
  margin-top: 1.5rem;
}

.divider {
  display: flex;
  align-items: center;
  text-align: center;
  margin: 1rem 0;
  color: var(--border, #888);
}

.divider::before,
.divider::after {
  content: '';
  flex: 1;
  border-bottom: 1px solid var(--border, #ccc);
}

.divider span {
  padding: 0 0.75rem;
  font-size: 0.85rem;
  text-transform: uppercase;
}

.google-btn-container {
  display: flex;
  justify-content: center;
  width: 100%;
}

.google-custom-btn {
  box-sizing: border-box;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.75rem;
  width: 100%;
  min-height: 44px;
  margin-top: 0;
  padding: 0.5rem 1rem;
  background: var(--surface, #ffffff);
  color: var(--fg, #3c4043);
  border: 1px solid var(--border, #dadce0);
  border-radius: 4px;
  font-family: inherit;
  font-size: 0.95rem;
  font-weight: 500;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
  transition: background-color 0.15s, border-color 0.15s, box-shadow 0.15s;
}

.google-custom-btn:hover:not(:disabled) {
  background: var(--surface-hover, #f8f9fa);
  border-color: #c6c6c6;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.12);
}

.google-icon {
  flex-shrink: 0;
}
</style>
