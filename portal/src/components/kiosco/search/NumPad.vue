<script setup>
import { computed } from 'vue';
import { isValidDni } from '@/utils/personnelValidation.js';
import AppIcon from '@/components/ui/AppIcon.vue';

const props = defineProps({
  modelValue: {
    type: String,
    default: '',
  },
  showSearch: {
    type: Boolean,
    default: true,
  },
  /** Id del input para asociar un <label for="..."> externo. */
  inputId: {
    type: String,
    default: 'kiosk-numpad-dni',
  },
  /** Nombre accesible si no hay label visible asociado. */
  ariaLabel: {
    type: String,
    default: 'DNI',
  },
});

const emit = defineEmits(['update:modelValue', 'search']);

const isValid = computed(() => isValidDni(props.modelValue));

function append(num) {
  if (props.modelValue.length < 8) {
    emit('update:modelValue', props.modelValue + String(num));
  }
}

function backspace() {
  emit('update:modelValue', props.modelValue.slice(0, -1));
}

function clear() {
  emit('update:modelValue', '');
}

function triggerSearch() {
  if (isValid.value) emit('search', props.modelValue);
}
</script>

<template>
  <div class="d-flex flex-column align-items-center w-100" style="max-width: 350px; margin: 0 auto">
    <input
      :id="inputId"
      type="text"
      :value="modelValue"
      readonly
      inputmode="none"
      autocomplete="off"
      class="form-control form-control-lg text-center fs-1 mb-1 fw-bold"
      placeholder="DNI"
      :aria-label="ariaLabel"
      style="min-height: 70px; letter-spacing: 2px"
    />

    <div class="row g-2 w-100">
      <div v-for="n in [1, 2, 3, 4, 5, 6, 7, 8, 9]" :key="n" class="col-4">
        <button
          class="btn btn-outline-secondary w-100 fs-2"
          type="button"
          style="min-height: 70px"
          :aria-label="`Dígito ${n}`"
          @click="append(n)"
        >
          {{ n }}
        </button>
      </div>
      <div class="col-4">
        <button
          class="btn btn-outline-danger w-100 fs-3 fw-bold"
          type="button"
          style="min-height: 70px"
          aria-label="Limpiar DNI"
          @click="clear"
        >
          C
        </button>
      </div>
      <div class="col-4">
        <button
          class="btn btn-outline-secondary w-100 fs-2"
          type="button"
          style="min-height: 70px"
          aria-label="Dígito 0"
          @click="append(0)"
        >
          0
        </button>
      </div>
      <div class="col-4">
        <button
          class="btn btn-outline-warning w-100 fs-3 fw-bold d-inline-flex align-items-center justify-content-center"
          type="button"
          style="min-height: 70px"
          aria-label="Borrar último dígito"
          @click="backspace"
        >
          <AppIcon name="backspace" :size="28" />
        </button>
      </div>

      <div v-if="showSearch" class="col-12 mt-3">
        <button
          class="btn btn-primary w-100 fs-3 fw-bold shadow-sm"
          type="button"
          style="min-height: 70px"
          :disabled="!isValid"
          @click="triggerSearch"
        >
          Buscar
        </button>
      </div>
    </div>
  </div>
</template>
