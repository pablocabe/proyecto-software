<script setup>
import { computed } from 'vue';

const props = defineProps({
  mealName: { type: String, required: true }, // Ej: 'Desayuno', 'Almuerzo'
  status: { type: String, required: true },   // 'pending', 'delivered', 'unauthorized'
  menuType: { type: String, default: '' },    // Ej: 'General', 'Hiposódico'
  modelValue: { type: Boolean, default: false } // Para el v-model (checkbox)
});

const emit = defineEmits(['update:modelValue']);

const toggle = () => {
  if (props.status === 'pending') {
    emit('update:modelValue', !props.modelValue);
  }
};

const cardStyles = computed(() => {
  if (props.status === 'pending') {
    return props.modelValue
      ? 'border-primary bg-primary text-white shadow'
      : 'border-secondary bg-white text-dark shadow-sm';
  }
  return 'border-light bg-light text-muted opacity-75';
});

const statusText = computed(() => {
  if (props.status === 'pending') return 'Autorizada';
  if (props.status === 'delivered') return 'Ya entregada';
  return 'No autorizada';
});
</script>

<template>
  <div
    class="card mb-3 rounded-4"
    :class="[cardStyles, status === 'pending' ? 'cursor-pointer' : '']"
    style="min-height: 80px; transition: all 0.2s; border-width: 2px;"
    @click="toggle"
  >
    <div class="card-body d-flex align-items-center justify-content-between p-3">

      <!-- Info de la comida -->
      <div>
        <h5 class="card-title fw-bold mb-1 fs-4">{{ mealName }}</h5>
        <div class="d-flex align-items-center gap-2" style="font-size: 1.1rem;">

          <!-- Íconos según estado -->
          <span v-if="status === 'pending'">🕒</span>
          <span v-else-if="status === 'delivered'">✅</span>
          <span v-else>❌</span>

          <span class="fw-semibold">{{ statusText }}</span>
          <span v-if="menuType" class="badge bg-secondary ms-2">{{ menuType }}</span>
        </div>
      </div>

      <!-- Checkbox grandote solo para las pendientes -->
      <div v-if="status === 'pending'" class="ms-3">
        <div
          class="rounded-circle border border-3 d-flex align-items-center justify-content-center"
          :class="modelValue ? 'border-white bg-white text-primary' : 'border-secondary bg-light'"
          style="width: 48px; height: 48px;"
        >
          <span v-if="modelValue" class="fs-3 fw-bold">✓</span>
        </div>
      </div>

    </div>
  </div>
</template>

<style scoped>
.cursor-pointer {
  cursor: pointer;
}
</style>
