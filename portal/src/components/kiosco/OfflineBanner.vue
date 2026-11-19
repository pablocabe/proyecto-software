<script setup>
import { storeToRefs } from 'pinia';
import { useKioskStore } from '@/stores/kiosk';
import AppIcon from '@/components/ui/AppIcon.vue';

const kioskStore = useKioskStore();
const { apiOnline } = storeToRefs(kioskStore);
</script>

<template>
  <div
    v-if="!apiOnline"
    class="bg-danger text-white p-2 d-flex justify-content-center align-items-center gap-2 shadow fw-bold fs-5"
    style="z-index: 1050"
  >
    <AppIcon name="exclamation-triangle-fill" :size="22" class="flex-shrink-0" />
    <span>SISTEMA FUERA DE LÍNEA - Intentando reconectar...</span>
  </div>
</template>
