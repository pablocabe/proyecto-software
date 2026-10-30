<!--
  Formulario de email y contraseña de la ruta "/".
  El store guarda el token y completa la sesión con GET /api/auth/me.
-->

<script setup>
import { computed, ref } from 'vue';

import { ApiError } from '../services/api.js';
import { useSessionStore } from '../stores/session.js';

const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

const session = useSessionStore();

const email = ref('');
const password = ref('');
const fieldErrors = ref({ email: '', password: '' });
const notice = ref('');
const pending = ref(false);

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
</style>
