<script setup>
import { storeToRefs } from 'pinia';
import { useKioskStore } from '@/stores/kiosk';

const kioskStore = useKioskStore();
const { apiOnline } = storeToRefs(kioskStore);
</script>

<template>
  <div
    v-if="!apiOnline"
    class="bg-danger text-white p-2 d-flex justify-content-center align-items-center shadow fw-bold fs-5"
    style="z-index: 1050"
  >
    <span class="me-2">⚠️</span> SISTEMA FUERA DE LÍNEA - Intentando reconectar...
  </div>
</template>
