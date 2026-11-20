<script setup>
import { onMounted, onUnmounted, ref, computed } from 'vue';
import { RouterView, useRoute, useRouter } from 'vue-router';

import { ApiError, setMaintenanceHandler } from './services/api.js';
import { useConfigurationStore } from './stores/configuration.js';
import { useSessionStore } from './stores/session.js';
import { homeRouteName, roleAllowed } from './utils/roles.js';
import MaintenanceView from './views/MaintenanceView.vue';

import AppLayout from './layouts/AppLayout.vue';
import KioskLayout from './layouts/KioskLayout.vue';
import AppFeedback from './components/layout/AppFeedback.vue';

const MAINTENANCE_POLL_MS = 15000;

const configuration = useConfigurationStore();
const session = useSessionStore();
const route = useRoute();
const router = useRouter();

const status = ref('loading');
const message = ref('');
const pending = ref(false);
let pollTimer = null;

const currentLayout = computed(() => {
  if (route.meta.layout === 'app') return AppLayout;
  if (route.meta.layout === 'kiosk') return KioskLayout;
  return 'div'; // Para el login o error (sin menú)
});

function stopPolling() {
  if (pollTimer !== null) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

function startPolling() {
  if (pollTimer === null) {
    pollTimer = setInterval(() => {
      refresh();
    }, MAINTENANCE_POLL_MS);
  }
}

function showMaintenance(text) {
  const trimmed = typeof text === 'string' ? text.trim() : '';
  message.value = trimmed || 'El sitio se encuentra en mantenimiento.';
  status.value = 'maintenance';
  startPolling();
}

// En setup (no en onMounted): un 503 del guard en la navegación inicial ya abre la pantalla.
setMaintenanceHandler(showMaintenance);

/** Si el guard dejó al usuario en login durante el 503, al salir hay que mandarlo al home. */
function resumeAfterMaintenance() {
  if (!session.user || route.name !== 'login') {
    return;
  }
  const redirectPath = route.query.redirect;
  if (typeof redirectPath === 'string' && redirectPath !== '') {
    const target = router.resolve(redirectPath);
    if (roleAllowed(target?.meta?.roles, session.user.role)) {
      router.replace({ path: redirectPath });
      return;
    }
  }
  const home = homeRouteName(session.user.role);
  if (home) {
    router.replace({ name: home });
  }
}

async function refresh() {
  if (pending.value) {
    return;
  }
  pending.value = true;
  try {
    const config = await configuration.load();
    if (config.is_maintenance) {
      showMaintenance(config.maintenance_message);
      return;
    }
    try {
      await session.restore();
    } catch (error) {
      // Un 503 durante /me ya disparó showMaintenance vía api.js. El token no se toca.
      if (error instanceof ApiError && error.status === 503) {
        return;
      }
      // Sin /me no hay usuario en pantalla. El token sigue. Un 401 ya cerró la sesión.
    }
    stopPolling();
    status.value = 'ready';
    message.value = '';
    resumeAfterMaintenance();
  } catch (error) {
    // Ya en mantenimiento: un blip de red no corta el poll ni cambia la pantalla.
    if (status.value === 'maintenance') {
      return;
    }
    stopPolling();
    status.value = 'error';
    message.value = error instanceof ApiError ? error.message : 'No se pudo leer la configuración.';
  } finally {
    pending.value = false;
  }
}

onMounted(() => {
  refresh();
});

onUnmounted(() => {
  stopPolling();
  setMaintenanceHandler(null);
});
</script>

<template>
  <AppFeedback />

  <p v-if="status === 'loading'" class="loading">Cargando…</p>
  <MaintenanceView
    v-else-if="status === 'maintenance'"
    :message="message"
    :pending="pending"
    @retry="refresh"
  />
  <MaintenanceView
    v-else-if="status === 'error'"
    title="No se pudo conectar"
    :message="message"
    :pending="pending"
    @retry="refresh"
  />
  <component :is="currentLayout" v-else>
    <RouterView />
  </component>
</template>

<style>
.loading {
  margin: 0;
  padding: 1.5rem;
}
</style>
