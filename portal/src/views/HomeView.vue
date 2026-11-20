<!--
  Formulario de email y contraseña y Google Identity Services de la ruta "/".
  El store guarda el token; esta vista (y el guard del router) redirigen según el rol.
-->

<script setup>
import { onMounted, ref } from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { homeRouteName, roleAllowed } from '../utils/roles.js';
import { ApiError } from '../services/api.js';
import { useSessionStore } from '../stores/session.js';
import { useTheme } from '../composables/useTheme.js';
import AppIcon from '../components/ui/AppIcon.vue';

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

const { isDarkMode, toggleTheme } = useTheme();
let isGoogleInitialized = false;

function toggleDarkMode() {
  toggleTheme();
  initGoogleSignIn();
}

function redirectByRole() {
  const redirectPath = route.query.redirect;

  if (redirectPath) {
    const targetRoute = router.resolve(redirectPath);
    if (roleAllowed(targetRoute?.meta?.roles, session.user.role)) {
      router.replace({ path: redirectPath });
      return;
    }
  }

  const home = homeRouteName(session.user.role);
  if (home) {
    router.replace({ name: home });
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

    // Inicializar SOLO la primera vez
    if (!isGoogleInitialized) {
      window.google.accounts.id.initialize({
        client_id: googleClientId,
        callback: handleGoogleCallback,
      });
      isGoogleInitialized = true;
    }

    googleBtnRef.value.replaceChildren();
    // size medium: GIS no personaliza con el nombre de la cuenta de Google.
    window.google.accounts.id.renderButton(googleBtnRef.value, {
      theme: isDarkMode.value ? 'filled_black' : 'outline',
      size: 'medium',
      text: 'signin_with',
      shape: 'rectangular',
      width: 340,
      locale: 'es',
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
    notice.value =
      error instanceof ApiError ? error.message : 'No se pudo iniciar sesión con Google.';
  } finally {
    pending.value = false;
  }
}

onMounted(() => {
  // Tras salir de mantenimiento (o F5 con token), el guard pudo dejar la ruta en login.
  if (session.user) {
    redirectByRole();
    return;
  }
  initGoogleSignIn();
});
</script>

<template>
  <main
    class="min-vh-100 d-flex align-items-center justify-content-center p-3 position-relative app-shell"
  >
    <div class="position-absolute top-0 end-0 p-3">
      <button
        class="btn btn-outline-secondary btn-sm"
        type="button"
        title="Alternar tema"
        aria-label="Cambiar tema claro u oscuro"
        @click="toggleDarkMode"
      >
        {{ isDarkMode ? 'Claro' : 'Oscuro' }}
      </button>
    </div>

    <div class="card border w-100 auth-panel" style="max-width: 440px">
      <div class="card-body p-4 p-sm-5">
        <form novalidate @submit.prevent="submit">
          <div class="text-center mb-4">
            <h1 class="h4 fw-bold mb-1">Iniciar sesión</h1>
            <p class="text-muted small mb-0">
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
            <hr class="flex-grow-1 my-0" />
            <span class="px-3 text-muted text-uppercase small" style="font-size: 0.75rem">o</span>
            <hr class="flex-grow-1 my-0" />
          </div>

          <!-- color-scheme: light evita el marco blanco del iframe de GIS en dark mode -->
          <div
            v-if="googleClientId"
            ref="googleBtnRef"
            class="google-btn-host d-flex justify-content-center w-100"
          ></div>

          <button
            v-else
            type="button"
            class="btn btn-outline-secondary w-100 d-flex align-items-center justify-content-center gap-2 py-2 opacity-50"
            disabled
            title="Inicio de sesión con Google no configurado"
          >
            <AppIcon name="google" :size="20" class="flex-shrink-0" />
            <span>Iniciar sesión con Google</span>
          </button>
        </form>
      </div>
    </div>
  </main>
</template>
