<script setup>
import { useFeedbackStore } from '../../stores/feedback';

const feedback = useFeedbackStore();
</script>

<template>
  <div
    class="position-fixed top-0 end-0 p-3"
    style="z-index: 2000; min-width: 320px; max-width: 480px; pointer-events: none"
  >
    <div
      v-for="msg in feedback.messages"
      :key="msg.id"
      :class="[
        'alert',
        `alert-${msg.type}`,
        'alert-dismissible',
        'shadow-lg',
        'border',
        'fade',
        'show',
        'mb-2',
      ]"
      role="alert"
      style="pointer-events: auto"
    >
      {{ msg.message }}
      <button
        type="button"
        class="btn-close"
        @click="feedback.dismiss(msg.id)"
        aria-label="Cerrar"
      ></button>
    </div>
  </div>
</template>
