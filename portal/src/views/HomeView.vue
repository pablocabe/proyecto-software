<script setup>
import { ref, onMounted } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { ApiError } from '../services/api.js';
import { useSessionStore } from '../stores/session.js';

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

const session = useSessionStore();
const router = useRouter();
const route = useRoute();

const email = ref('');
const password = ref('');
const fieldErrors = ref({ email: '', password: '' });
const notice = ref('');
const pending = ref(false);

const isDarkMode = ref(false);

const toggleDarkMode = () => {
  isDarkMode.value = !isDarkMode.value;
  const theme = isDarkMode.value ? 'dark' : 'light';
  document.documentElement.setAttribute('data-bs-theme', theme);
  localStorage.setItem('theme', theme);
};

onMounted(() => {
  const savedTheme = localStorage.getItem('theme') || 'light';
  isDarkMode.value = savedTheme === 'dark';
  document.documentElement.setAttribute('data-bs-theme', savedTheme);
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

    console.log("El rol devuelto por el backend es EXACTAMENTE:", session.user.role);

    const redirectPath = route.query.redirect;
    if (redirectPath) {
      router.replace({ path: redirectPath });
    } else {
      if (session.user.role === 'Jefe de Servicio') router.replace({ name: 'jefe-pedidos' });
      else if (session.user.role === 'Servicio de Alimentación' || session.user.role === 'Servicio de Alimentacion') router.replace({ name: 'alimentacion-autorizaciones' });
      else if (session.user.role === 'Sector Comedor') router.replace({ name: 'comedor-kiosco' });
      else console.error("No se encontró redirección para el rol:", session.user.role);
    }
  } catch (error) {
    console.error("Error capturado:", error);
    notice.value = error instanceof ApiError ? error.message : 'No se pudo iniciar sesión.';
  }
}
</script>

<template>
  <main class="screen position-relative" :class="{ 'dark-mode': isDarkMode }">

    <div class="position-absolute top-0 end-0 p-3">
      <button
        class="btn btn-secondary rounded-circle shadow d-flex align-items-center justify-content-center"
        type="button"
        @click="toggleDarkMode"
        title="Alternar tema"
        style="width: 48px; height: 48px;"
      >
        <span class="fs-5">{{ isDarkMode ? '☀️' : '🌙' }}</span>
      </button>
    </div>

    <form class="panel" novalidate @submit.prevent="submit">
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
    </form>
  </main>
</template>

<style scoped>
.screen {
  /* 1. Definimos los colores por defecto (Modo Claro) acá mismo */
  --bg: #f8f9fa;
  --fg: #212529;
  --surface: #ffffff;
  --border: #dee2e6;
  --accent: #0d6efd;
  --accent-hover: #0b5ed7;

  box-sizing: border-box;
  min-height: 100vh;
  margin: 0;
  padding: 1.5rem;
  display: grid;
  place-items: center;
  /* 2. Le decimos al fondo y al texto que usen esas variables */
  background: var(--bg);
  color: var(--fg);
  transition: background-color 0.3s, color 0.3s; /* Efecto suave al cambiar */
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
  /* 3. Conectamos los inputs a las variables */
  border: 1px solid var(--border);
  border-radius: 0.25rem;
  background: var(--surface);
  color: var(--fg);
  font: inherit;
  transition: background-color 0.3s, color 0.3s, border-color 0.3s;
}

.field-error {
  display: block;
  margin-top: 0.35rem;
  color: #dc3545; /* Rojo directo */
  line-height: 1.4;
}

button[type="submit"] {
  margin-top: 1.5rem;
  min-width: 8rem;
  min-height: 48px;
  padding: 0.5rem 1rem;
  border: 0;
  border-radius: 0.25rem;
  /* 4. Conectamos el botón a las variables de acento */
  background: var(--accent);
  color: #fff;
  font: inherit;
  cursor: pointer;
  width: 100%;
}

button[type="submit"]:hover:not(:disabled) {
  background: var(--accent-hover);
}

button[type="submit"]:disabled {
  opacity: 0.6;
  cursor: default;
}

/* 5. Magia: Cuando Vue pone la clase .dark-mode, los colores cambian */
.screen.dark-mode {
  --bg: #212529;
  --fg: #f8f9fa;
  --surface: #2b3035;
  --border: #495057;
  --accent: #0d6efd;
  --accent-hover: #0b5ed7;
}
</style>
S
