<script setup>
import { computed } from 'vue';
import { useRouter } from 'vue-router';

import { homeRouteName } from '../utils/roles.js';
import { useSessionStore } from '../stores/session.js';

const router = useRouter();
const session = useSessionStore();

const homeName = computed(() => homeRouteName(session.user?.role));

async function handleLogout() {
  await session.logout();
  router.push({ name: 'login' });
}

function goHome() {
  if (homeName.value) {
    router.push({ name: homeName.value });
  }
}
</script>

<template>
  <div class="page-narrow mx-auto py-5 text-center">
    <span class="error-code">403</span>
    <h2 class="h4 fw-bold mt-2 mb-2">Acceso denegado</h2>
    <p class="text-muted mb-4">No tenés permisos para ver esta pantalla.</p>
    <div class="d-flex flex-wrap justify-content-center gap-2">
      <button
        v-if="homeName"
        type="button"
        class="btn btn-outline-secondary"
        @click="goHome"
      >
        Ir al inicio
      </button>
      <button type="button" class="btn btn-outline-danger" @click="handleLogout">
        Cerrar sesión
      </button>
    </div>
  </div>
</template>
