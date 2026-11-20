<script setup>
defineProps({
  title: {
    type: String,
    required: true,
  },
  headerClass: {
    type: String,
    default: 'bg-primary text-white',
  },
});

const emit = defineEmits(['close']);
</script>

<template>
  <div
    class="position-fixed top-0 start-0 w-100 h-100"
    style="background: rgba(0, 0, 0, 0.5); z-index: 1040"
    @click="emit('close')"
  ></div>

  <div
    class="kiosk-side-panel kiosk-slide-in position-fixed top-0 end-0 h-100 bg-body shadow-lg d-flex flex-column"
    style="z-index: 1050"
  >
    <div class="p-4 d-flex justify-content-between align-items-center" :class="headerClass">
      <h4 class="mb-0 fw-bold">{{ title }}</h4>
      <button
        class="btn btn-close btn-close-white"
        type="button"
        aria-label="Cerrar"
        @click="emit('close')"
      ></button>
    </div>

    <div class="p-4 flex-grow-1 overflow-auto">
      <slot></slot>
    </div>
  </div>
</template>

<style scoped>
.kiosk-slide-in {
  animation: slideIn 0.3s ease-out;
}

@keyframes slideIn {
  from {
    transform: translateX(100%);
  }
  to {
    transform: translateX(0);
  }
}
</style>
