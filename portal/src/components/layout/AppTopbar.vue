<script setup>
import { useRouter } from 'vue-router';

import { ROLE_JEFE } from '../../utils/roles.js';
import { useTheme } from '../../composables/useTheme.js';
import { useSessionStore } from '../../stores/session';
import AppIcon from '../ui/AppIcon.vue';

const router = useRouter();
const session = useSessionStore();
const { isDarkMode, toggleTheme } = useTheme();

const handleLogout = async () => {
  await session.logout();
  router.push({ name: 'login' });
};
</script>

<template>
  <header class="navbar app-topbar px-2 px-sm-3 py-2 border-bottom flex-nowrap">
    <div class="d-flex align-items-center me-2 flex-shrink-0">
      <button
        class="btn btn-outline-secondary d-md-none me-2 p-1 p-sm-2 d-inline-flex align-items-center justify-content-center"
        type="button"
        data-bs-toggle="offcanvas"
        data-bs-target="#sidebarMenu"
        aria-controls="sidebarMenu"
        aria-label="Abrir menú"
      >
        <AppIcon name="list" :size="18" />
      </button>
      <span class="navbar-brand mb-0 h1 fs-6 fs-md-5 fw-bold text-truncate brand-text">
        Alimentación Portal
      </span>
    </div>

    <div
      class="d-flex align-items-center gap-1 gap-sm-2 ms-auto flex-shrink-1 overflow-hidden"
      v-if="session.user"
    >
      <!-- Datos del usuario -->
      <div class="me-1 me-sm-2 text-end lh-sm user-info-block text-truncate">
        <div class="fw-bold text-truncate user-name">
          {{ session.user.first_name }} {{ session.user.last_name }}
        </div>
        <small class="text-body-secondary text-truncate d-block user-details">
          {{ session.user.role }}
          <template v-if="session.user.role === ROLE_JEFE">
            &bull; {{ session.user.sector ? session.user.sector.name : 'Sin sector' }}
          </template>
        </small>
      </div>

      <button
        type="button"
        class="btn btn-sm btn-outline-secondary px-2 flex-shrink-0"
        title="Alternar tema oscuro/claro"
        aria-label="Cambiar tema claro u oscuro"
        @click="toggleTheme"
      >
        {{ isDarkMode ? 'Claro' : 'Oscuro' }}
      </button>

      <button
        type="button"
        class="btn btn-outline-danger btn-sm px-2 flex-shrink-0"
        title="Cerrar sesión"
        aria-label="Cerrar sesión"
        @click="handleLogout"
      >
        <span class="d-none d-sm-inline">Cerrar sesión</span>
        <span class="d-sm-none">Salir</span>
      </button>
    </div>
  </header>
</template>

<style scoped>
.brand-text {
  max-width: min(40vw, 220px);
}
.user-info-block {
  max-width: min(35vw, 200px);
}
.user-name {
  font-size: 0.875rem;
}
.user-details {
  font-size: 0.75rem;
}
@media (max-width: 575.98px) {
  .brand-text {
    max-width: 140px;
  }
  .user-info-block {
    max-width: 110px;
  }
}
</style>
