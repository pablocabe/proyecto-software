<script setup>
import { useFeedbackStore } from '../../stores/feedback';

const feedback = useFeedbackStore();
</script>

<template>
  <div class="position-fixed top-0 end-0 p-3" style="z-index: 1055; min-width: 300px">
    <div
      v-for="msg in feedback.messages"
      :key="msg.id"
      :class="['alert', `alert-${msg.type}`, 'alert-dismissible', 'shadow', 'fade', 'show']"
      role="alert"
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
