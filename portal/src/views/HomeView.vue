<!--
  Formulario de email y contraseña y Google Identity Services de la ruta "/".
  El store guarda el token y redirige según el rol con Vue Router.
-->

<script setup>
import { onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { ApiError } from '../services/api.js';
import { useSessionStore } from '../stores/session.js';

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

const router = useRouter();
const route = useRoute();
const session = useSessionStore();

const email = ref('');
const password = ref('');
const fieldErrors = ref({ email: '', password: '' });
const notice = ref('');
const pending = ref(false);
const googleBtnRef = ref(null);

const googleClientId = import.meta.env.VITE_GOOGLE_CLIENT_ID || '';

const isDarkMode = ref(false);

const toggleDarkMode = () => {
  isDarkMode.value = !isDarkMode.value;
  const theme = isDarkMode.value ? 'dark' : 'light';
  document.documentElement.setAttribute('data-bs-theme', theme);
  localStorage.setItem('theme', theme);
  initGoogleSignIn();
};

function redirectByRole() {
  const redirectPath = route.query.redirect;
  if (redirectPath) {
    router.replace({ path: redirectPath });
    return;
  }
  const role = session.user?.role;
  if (role === 'Jefe de Servicio') {
    router.replace({ name: 'jefe-pedidos' });
  } else if (role === 'Servicio de Alimentación' || role === 'Servicio de Alimentacion') {
    router.replace({ name: 'alimentacion-autorizaciones' });
  } else if (role === 'Sector Comedor') {
    router.replace({ name: 'comedor-kiosco' });
  } else {
    console.error('No se encontró redirección para el rol:', role);
  }
}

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
    redirectByRole();
  } catch (error) {
    console.error('Error capturado en login:', error);
    notice.value = error instanceof ApiError ? error.message : 'No se pudo iniciar sesión.';
  } finally {
    pending.value = false;
  }
}

function initGoogleSignIn() {
  if (!googleClientId) {
    return;
  }

  const render = () => {
    if (!window.google?.accounts?.id || !googleBtnRef.value) {
      return;
    }
    googleBtnRef.value.replaceChildren();
    window.google.accounts.id.initialize({
      client_id: googleClientId,
      callback: handleGoogleCallback,
    });
    window.google.accounts.id.renderButton(googleBtnRef.value, {
      theme: isDarkMode.value ? 'filled_black' : 'outline',
      size: 'large',
      text: 'signin_with',
      shape: 'rectangular',
      width: 340,
    });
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
      'Si tenés un ID Token de Google para probar el endpoint POST /api/auth/google, pegalo acá:',
  );
  if (token && token.trim() !== '') {
    handleGoogleCallback({ credential: token.trim() });
  } else {
    notice.value =
      'Para usar el login real de Google, configurá VITE_GOOGLE_CLIENT_ID en portal/.env con tu Client ID de Google Cloud Console.';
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
    redirectByRole();
  } catch (error) {
    console.error('Error capturado en Google login:', error);
    notice.value =
      error instanceof ApiError ? error.message : 'No se pudo iniciar sesión con Google.';
  } finally {
    pending.value = false;
  }
}

onMounted(() => {
  const savedTheme = localStorage.getItem('theme') || 'light';
  isDarkMode.value = savedTheme === 'dark';
  document.documentElement.setAttribute('data-bs-theme', savedTheme);
  initGoogleSignIn();
});
</script>

<template>
  <main class="min-vh-100 d-flex align-items-center justify-content-center p-3 position-relative">
    <div class="position-absolute top-0 end-0 p-3">
      <button
        class="btn btn-secondary rounded-circle shadow d-flex align-items-center justify-content-center"
        type="button"
        title="Alternar tema"
        style="width: 44px; height: 44px"
        @click="toggleDarkMode"
      >
        <span class="fs-5">{{ isDarkMode ? '☀️' : '🌙' }}</span>
      </button>
    </div>

    <div class="card shadow-sm border w-100" style="max-width: 440px">
      <div class="card-body p-4 p-sm-5">
        <form novalidate @submit.prevent="submit">
          <div class="text-center mb-4">
            <h1 class="h4 fw-bold mb-1">Iniciar sesión</h1>
            <p class="text-secondary small mb-0">
              Hospital Interzonal de Agudos Especializado en Pediatría "Sor María Ludovica"
            </p>
          </div>

          <div v-if="notice" class="alert alert-danger py-2 small" role="alert">
            {{ notice }}
          </div>

          <div class="mb-3">
            <label for="email" class="form-label small fw-semibold">Email</label>
            <input
              id="email"
              v-model="email"
              type="email"
              class="form-control"
              :class="{ 'is-invalid': fieldErrors.email }"
              autocomplete="username"
              placeholder="nombre@hospital.gob.ar"
              :disabled="pending"
            />
            <div v-if="fieldErrors.email" class="invalid-feedback">
              {{ fieldErrors.email }}
            </div>
          </div>

          <div class="mb-4">
            <label for="password" class="form-label small fw-semibold">Contraseña</label>
            <input
              id="password"
              v-model="password"
              type="password"
              class="form-control"
              :class="{ 'is-invalid': fieldErrors.password }"
              autocomplete="current-password"
              :disabled="pending"
            />
            <div v-if="fieldErrors.password" class="invalid-feedback">
              {{ fieldErrors.password }}
            </div>
          </div>

          <button
            type="submit"
            class="btn btn-primary w-100 py-2 fw-semibold d-flex align-items-center justify-content-center gap-2"
            :disabled="pending"
          >
            <span
              v-if="pending"
              class="spinner-border spinner-border-sm"
              role="status"
              aria-hidden="true"
            ></span>
            <span>Entrar</span>
          </button>

          <div class="d-flex align-items-center my-4">
            <hr class="flex-grow-1 my-0 text-secondary opacity-25" />
            <span class="px-3 text-secondary text-uppercase small" style="font-size: 0.75rem"
              >o</span
            >
            <hr class="flex-grow-1 my-0 text-secondary opacity-25" />
          </div>

          <div
            v-if="googleClientId"
            ref="googleBtnRef"
            class="d-flex justify-content-center w-100"
          ></div>

          <button
            v-else
            type="button"
            class="btn btn-outline-secondary w-100 d-flex align-items-center justify-content-center gap-2 py-2"
            :disabled="pending"
            @click="handleCustomGoogleClick"
          >
            <svg
              class="flex-shrink-0"
              viewBox="0 0 24 24"
              width="20"
              height="20"
              aria-hidden="true"
            >
              <path
                fill="#4285F4"
                d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"
              />
              <path
                fill="#34A853"
                d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"
              />
              <path
                fill="#FBBC05"
                d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"
              />
              <path
                fill="#EA4335"
                d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"
              />
            </svg>
            <span>Iniciar sesión con Google</span>
          </button>
        </form>
      </div>
    </div>
  </main>
</template>
