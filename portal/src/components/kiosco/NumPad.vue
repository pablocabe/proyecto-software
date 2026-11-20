<script setup>
import { computed } from 'vue';

const props = defineProps({
  modelValue: {
    type: String,
    default: ''
  }
});

const emit = defineEmits(['update:modelValue', 'search']);

const append = (num) => {
  if (props.modelValue.length < 8) {
    emit('update:modelValue', props.modelValue + num);
  }
};

const backspace = () => {
  emit('update:modelValue', props.modelValue.slice(0, -1));
};

const clear = () => {
  emit('update:modelValue', '');
};

const triggerSearch = () => {
  if (isValid.value) {
    emit('search', props.modelValue);
  }
};

const isValid = computed(() => {
  const len = props.modelValue.length;
  return len === 7 || len === 8;
});
</script>

<template>
  <div class="d-flex flex-column align-items-center w-100" style="max-width: 350px; margin: 0 auto;">

    <!-- Input bloqueado para OS -->
    <input
      type="text"
      :value="modelValue"
      readonly
      class="form-control form-control-lg text-center fs-1 mb-1 fw-bold bg-white"
      placeholder="DNI"
      style="min-height: 70px; letter-spacing: 2px;"
    />

    <!-- Grilla de botones táctiles -->
    <div class="row g-2 w-100">
      <div class="col-4" v-for="n in [1, 2, 3, 4, 5, 6, 7, 8, 9]" :key="n">
        <button class="btn btn-outline-dark w-100 fs-2" style="min-height: 70px;" @click="append(n)">
          {{ n }}
        </button>
      </div>
      <div class="col-4">
        <button class="btn btn-outline-danger w-100 fs-3 fw-bold" style="min-height: 70px;" @click="clear()">C</button>
      </div>
      <div class="col-4">
        <button class="btn btn-outline-dark w-100 fs-2" style="min-height: 70px;" @click="append(0)">0</button>
      </div>
      <div class="col-4">
        <button class="btn btn-outline-warning w-100 fs-3 text-dark fw-bold" style="min-height: 70px;" @click="backspace()">⌫</button>
      </div>

      <!-- Botón de búsqueda -->
      <div class="col-12 mt-3">
        <button
          class="btn btn-primary w-100 fs-3 fw-bold shadow-sm"
          style="min-height: 70px;"
          :disabled="!isValid"
          @click="triggerSearch"
        >
          Buscar
        </button>
      </div>
    </div>
  </div>
</template>
