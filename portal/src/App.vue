<script setup>
import { onMounted, onUnmounted, ref, computed } from 'vue';
import { RouterView, useRoute } from 'vue-router';

import { ApiError, setMaintenanceHandler } from './services/api.js';
import { useConfigurationStore } from './stores/configuration.js';
import { useSessionStore } from './stores/session.js';
import MaintenanceView from './views/MaintenanceView.vue';

import AppLayout from './layouts/AppLayout.vue';
import KioskLayout from './layouts/KioskLayout.vue';
import AppFeedback from './components/layout/AppFeedback.vue';

const MAINTENANCE_POLL_MS = 15000;

const configuration = useConfigurationStore();
const session = useSessionStore();
const route = useRoute();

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
      // Un 503 durante /me vuelve a abrir el mantenimiento. El token no se toca.
      if (status.value === 'maintenance' || (error instanceof ApiError && error.status === 503)) {
        return;
      }
      // Sin /me no hay usuario en pantalla. El token sigue. Un 401 ya cerró la sesión.
    }
    if (status.value === 'maintenance') {
      return;
    }
    stopPolling();
    status.value = 'ready';
    message.value = '';
  } catch (error) {
    stopPolling();
    status.value = 'error';
    message.value = error instanceof ApiError ? error.message : 'No se pudo leer la configuración.';
  } finally {
    pending.value = false;
  }
}

onMounted(() => {
  setMaintenanceHandler(showMaintenance);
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
