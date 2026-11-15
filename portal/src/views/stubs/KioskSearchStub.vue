<script setup>
import { onMounted, onUnmounted, ref } from 'vue';

import { checkHealth } from '../../services/health.js';

const POLL_MS = 30000;
const offline = ref(false);
let pollTimer = null;

async function ping() {
  offline.value = !(await checkHealth());
}

onMounted(() => {
  ping();
  pollTimer = setInterval(ping, POLL_MS);
});

onUnmounted(() => {
  clearInterval(pollTimer);
});
</script>

<template>
  <div>
    <div v-if="offline" class="alert alert-danger mb-3" role="alert">
      Sin conexión con el servidor
    </div>
    <h2>Kiosco Comedor</h2>
    <p>Kiosco Comedor.</p>
  </div>
</template>
