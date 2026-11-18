<script setup>
import { useRouter } from 'vue-router';

import { ROLE_JEFE } from '../../utils/roles.js';
import { useTheme } from '../../composables/useTheme.js';
import { useSessionStore } from '../../stores/session';

const router = useRouter();
const session = useSessionStore();
const { isDarkMode, toggleTheme } = useTheme();

const handleLogout = async () => {
  try {
    await session.logout();
  } catch (error) {
    console.error('Error al cerrar sesión:', error);
  } finally {
    router.push({ name: 'login' });
  }
};
</script>

<template>
  <header class="navbar app-topbar px-3 border-bottom">
    <div class="d-flex align-items-center">
      <button
        class="btn btn-outline-secondary d-md-none me-2 p-2"
        type="button"
        data-bs-toggle="offcanvas"
        data-bs-target="#sidebarMenu"
        aria-controls="sidebarMenu"
        aria-label="Abrir menú"
      >
        ☰
      </button>
      <span class="navbar-brand mb-0 h1">Alimentación Portal</span>
    </div>

    <div class="d-flex align-items-center gap-2" v-if="session.user">
      <!-- Datos del usuario -->
      <div class="me-3 text-end lh-sm">
        <div class="fw-bold">{{ session.user.first_name }} {{ session.user.last_name }}</div>
        <small class="text-body-secondary">
          {{ session.user.role }}
          <template v-if="session.user.role === ROLE_JEFE">
            &bull; {{ session.user.sector ? 'Sector: ' + session.user.sector.name : 'Sin sector' }}
          </template>
        </small>
      </div>

      <button
        type="button"
        class="btn btn-sm btn-outline-secondary"
        title="Alternar tema oscuro/claro"
        aria-label="Cambiar tema claro u oscuro"
        @click="toggleTheme"
      >
        {{ isDarkMode ? 'Claro' : 'Oscuro' }}
      </button>

      <button type="button" class="btn btn-outline-danger btn-sm" @click="handleLogout">
        Cerrar sesión
      </button>
    </div>
  </header>
</template>
