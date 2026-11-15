<script setup>
const props = defineProps({
  modelValue: {
    type: Object,
    required: true,
    // { mode: 'included' | 'third', personId, dni, name }
  },
  people: {
    type: Array,
    default: () => [],
    // [{ id, name }]
  },
});

const emit = defineEmits(['update:modelValue']);

function patch(partial) {
  emit('update:modelValue', { ...props.modelValue, ...partial });
}

function isIncludedSelected(personId) {
  if (props.modelValue.mode !== 'included') return false;
  if (props.people.length === 1) return true;
  return props.modelValue.personId === personId;
}

function selectIncluded(personId) {
  patch({ mode: 'included', personId });
}

function selectThird() {
  patch({ mode: 'third', personId: null });
}
</script>

<template>
  <div class="card border-0 shadow-sm rounded-4 text-start bg-light p-3">
    <h5 class="fw-bold mb-3 fs-4">¿Quién retira?</h5>

    <div class="d-flex flex-column gap-2 mb-3">
      <button
        v-for="person in people"
        :key="person.id"
        class="btn fw-bold fs-5 d-flex align-items-center justify-content-center gap-2"
        type="button"
        :class="
          isIncludedSelected(person.id)
            ? 'btn-primary'
            : 'btn-outline-secondary bg-white text-dark'
        "
        style="min-height: 70px; border-width: 2px"
        @click="selectIncluded(person.id)"
      >
        <span v-if="isIncludedSelected(person.id)">✓</span>
        {{ people.length === 1 ? 'El titular' : person.name }}
      </button>

      <button
        class="btn fw-bold fs-5 d-flex align-items-center justify-content-center gap-2"
        type="button"
        :class="
          modelValue.mode === 'third' ? 'btn-primary' : 'btn-outline-secondary bg-white text-dark'
        "
        style="min-height: 70px; border-width: 2px"
        @click="selectThird"
      >
        <span v-if="modelValue.mode === 'third'">✓</span>
        Otra persona
      </button>
    </div>

    <div v-if="modelValue.mode === 'third'" class="p-3 bg-white border rounded-3 mt-2">
      <div class="mb-3">
        <label class="form-label text-muted fw-bold">DNI del responsable</label>
        <input
          type="text"
          class="form-control form-control-lg fs-4"
          placeholder="Ej: 30111222"
          inputmode="numeric"
          maxlength="8"
          :value="modelValue.dni"
          @input="(e) => patch({ dni: e.target.value })"
        />
      </div>
      <div>
        <label class="form-label text-muted fw-bold">Nombre y Apellido</label>
        <input
          type="text"
          class="form-control form-control-lg fs-4"
          placeholder="Ej: Ana Gómez"
          :value="modelValue.name"
          @input="(e) => patch({ name: e.target.value })"
        />
      </div>
    </div>
  </div>
</template>
