<script setup>
import { computed } from 'vue';
import AppIcon from '@/components/ui/AppIcon.vue';

const props = defineProps({
  mealName: { type: String, required: true },
  status: { type: String, required: true }, // 'pending' | 'delivered' | 'unauthorized'
  menuType: { type: String, default: '' },
  modelValue: { type: Boolean, default: false },
});

const emit = defineEmits(['update:modelValue']);

const isSelectable = computed(() => props.status === 'pending');

const toggle = () => {
  if (isSelectable.value) {
    emit('update:modelValue', !props.modelValue);
  }
};

const onKeydown = (event) => {
  if (!isSelectable.value) return;
  if (event.key === 'Enter' || event.key === ' ') {
    event.preventDefault();
    toggle();
  }
};

const cardClass = computed(() => {
  const base = `kiosk-meal-card kiosk-meal-card--${props.status}`;
  if (props.status === 'pending' && props.modelValue) return `${base} is-selected`;
  return base;
});

const statusText = computed(() => {
  if (props.status === 'pending') return 'Autorizada';
  if (props.status === 'delivered') return 'Ya entregada';
  return 'No autorizada';
});

const statusBadgeClass = computed(() => {
  if (props.status === 'pending') return 'badge-status-authorized';
  if (props.status === 'delivered') return 'badge-neutral';
  return 'badge-status-rejected';
});

const statusIconName = computed(() => {
  if (props.status === 'pending') return 'clock';
  if (props.status === 'delivered') return 'check-circle-fill';
  return 'x-circle-fill';
});
</script>

<template>
  <div
    class="card mb-3 rounded-4"
    :class="[cardClass, isSelectable ? 'cursor-pointer' : '']"
    :role="isSelectable ? 'button' : undefined"
    :tabindex="isSelectable ? 0 : undefined"
    :aria-pressed="isSelectable ? modelValue : undefined"
    :aria-label="
      isSelectable
        ? `${mealName}: ${statusText}${menuType ? `, menú ${menuType}` : ''}. ${modelValue ? 'Seleccionada' : 'No seleccionada'}`
        : undefined
    "
    @click="toggle"
    @keydown="onKeydown"
  >
    <div class="card-body d-flex align-items-center justify-content-between p-3">
      <div>
        <h5 class="card-title fw-bold mb-2 fs-4">{{ mealName }}</h5>
        <div class="d-flex align-items-center flex-wrap gap-2">
          <span
            class="badge d-inline-flex align-items-center gap-1 px-2 py-1 fs-6"
            :class="statusBadgeClass"
          >
            <AppIcon :name="statusIconName" :size="15" />
            <span>{{ statusText }}</span>
          </span>

          <span v-if="menuType" class="badge kiosk-meal-card__badge px-2 py-1 fs-6">
            {{ menuType }}
          </span>
        </div>
      </div>

      <div v-if="status === 'pending'" class="ms-3" aria-hidden="true">
        <div
          class="kiosk-meal-card__check rounded-circle border border-3 d-flex align-items-center justify-content-center"
          style="width: 48px; height: 48px"
        >
          <AppIcon v-if="modelValue" name="check-lg" :size="28" />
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
