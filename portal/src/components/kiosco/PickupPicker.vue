<script setup>
const props = defineProps({
  modelValue: {
    type: Object,
    required: true,
    // formato: { mode: 'included' | 'third', dni: '', name: '' }
  },
});

const emit = defineEmits(['update:modelValue']);

const setMode = (mode) => {
  emit('update:modelValue', { ...props.modelValue, mode });
};

const updateThirdParty = (field, value) => {
  emit('update:modelValue', { ...props.modelValue, [field]: value });
};
</script>

<template>
  <div class="card border-0 shadow-sm rounded-4 text-start bg-light p-3">
    <h5 class="fw-bold mb-3 fs-4">¿Quién retira?</h5>

    <div class="d-flex gap-3 mb-3">
      <!-- Botón Titular -->
      <button
        class="btn flex-grow-1 fw-bold fs-5 d-flex align-items-center justify-content-center gap-2"
        :class="
          modelValue.mode === 'included'
            ? 'btn-primary'
            : 'btn-outline-secondary bg-white text-dark'
        "
        style="min-height: 70px; border-width: 2px"
        @click="setMode('included')"
      >
        <span v-if="modelValue.mode === 'included'">✓</span>
        El titular
      </button>

      <!-- Botón Tercero -->
      <button
        class="btn flex-grow-1 fw-bold fs-5 d-flex align-items-center justify-content-center gap-2"
        :class="
          modelValue.mode === 'third' ? 'btn-primary' : 'btn-outline-secondary bg-white text-dark'
        "
        style="min-height: 70px; border-width: 2px"
        @click="setMode('third')"
      >
        <span v-if="modelValue.mode === 'third'">✓</span>
        Otra persona
      </button>
    </div>

    <!-- Formulario para Tercero (solo se muestra si mode === 'third') -->
    <div v-if="modelValue.mode === 'third'" class="p-3 bg-white border rounded-3 mt-2">
      <div class="mb-3">
        <label class="form-label text-muted fw-bold">DNI del responsable</label>
        <!-- Nota: En la versión final le conectaremos el NumPad acá también -->
        <input
          type="text"
          class="form-control form-control-lg fs-4"
          placeholder="Ej: 30111222"
          inputmode="numeric"
          maxlength="8"
          :value="modelValue.dni"
          @input="(e) => updateThirdParty('dni', e.target.value)"
        />
      </div>
      <div>
        <label class="form-label text-muted fw-bold">Nombre y Apellido</label>
        <input
          type="text"
          class="form-control form-control-lg fs-4"
          placeholder="Ej: Ana Gómez"
          :value="modelValue.name"
          @input="(e) => updateThirdParty('name', e.target.value)"
        />
      </div>
    </div>
  </div>
</template>
