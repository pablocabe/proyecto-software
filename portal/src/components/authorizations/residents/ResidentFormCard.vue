<script setup>
import { ref, computed, watch } from 'vue';
import { createPersonnel, updatePersonnel } from '../../../services/personnel.js';
import {
  emptyPersonnelErrors,
  validatePersonnelFields,
  parsePersonnelApiError,
} from '../../../utils/personnelValidation.js';

const props = defineProps({
  resident: {
    type: Object,
    default: null,
  },
  residenteTypeId: {
    type: Number,
    default: null,
  },
  menuTypes: {
    type: Array,
    default: () => [],
  },
});

const emit = defineEmits(['cancel', 'saved']);

const isEditing = computed(() => Boolean(props.resident?.id));

const firstName = ref('');
const lastName = ref('');
const dni = ref('');
const menuTypeId = ref('');
const saving = ref(false);
const globalError = ref('');
const errors = ref(emptyPersonnelErrors());

function resetForm() {
  if (props.resident) {
    firstName.value = props.resident.first_name || '';
    lastName.value = props.resident.last_name || '';
    dni.value = props.resident.dni || '';
    menuTypeId.value =
      props.resident.menu_type?.id || props.resident.menu_type_id || props.menuTypes?.[0]?.id || '';
  } else {
    firstName.value = '';
    lastName.value = '';
    dni.value = '';
    menuTypeId.value = props.menuTypes?.[0]?.id || '';
  }
  globalError.value = '';
  errors.value = emptyPersonnelErrors();
}

watch(
  () => props.resident,
  () => {
    resetForm();
  },
  { immediate: true },
);

function handleCancel() {
  if (saving.value) return;
  emit('cancel');
}

function validate() {
  globalError.value = '';
  const result = validatePersonnelFields({
    firstName: firstName.value,
    lastName: lastName.value,
    dni: dni.value,
    menuTypeId: menuTypeId.value,
  });
  errors.value = result.errors;

  if (!props.residenteTypeId) {
    globalError.value = 'No se pudo identificar el tipo de personal Residente.';
    return false;
  }

  return result.valid;
}

async function handleSubmit() {
  if (!validate()) return;

  saving.value = true;
  globalError.value = '';

  const payload = {
    first_name: firstName.value.trim(),
    last_name: lastName.value.trim(),
    dni: dni.value.trim(),
    personnel_type_id: Number(props.residenteTypeId),
    sector_id: null,
    menu_type_id: Number(menuTypeId.value),
    is_active: true,
  };

  try {
    let saved;
    if (isEditing.value) {
      saved = await updatePersonnel(props.resident.id, payload);
    } else {
      saved = await createPersonnel(payload);
    }
    emit('saved', { resident: saved, isEditing: isEditing.value });
  } catch (err) {
    const parsed = parsePersonnelApiError(
      err,
      isEditing.value
        ? 'No se pudo actualizar la ficha del residente.'
        : 'No se pudo dar de alta al residente.',
    );
    errors.value = parsed.fieldErrors;
    globalError.value = parsed.globalError;
  } finally {
    saving.value = false;
  }
}
</script>

<template>
  <div class="card border shadow-sm mb-3" style="background: var(--surface)">
    <div class="card-body p-3">
      <div class="d-flex justify-content-between align-items-center mb-2">
        <div class="d-flex align-items-center gap-2 flex-wrap">
          <h6 class="fw-bold mb-0">
            {{ isEditing ? 'Modificar Ficha de Residente' : 'Nueva Ficha de Residente' }}
          </h6>
          <span class="badge badge-role small">Residente rotativo · Sin sector fijo</span>
        </div>
        <button
          type="button"
          class="btn-close btn-sm"
          aria-label="Cerrar formulario"
          :disabled="saving"
          @click="handleCancel"
        ></button>
      </div>

      <div v-if="globalError" class="alert alert-danger py-2 mb-2 small">
        {{ globalError }}
      </div>

      <form novalidate @submit.prevent="handleSubmit">
        <div class="row g-2">
          <div class="col-sm-6 col-md-3">
            <label for="res-first-name" class="form-label small fw-semibold mb-1">
              Nombre <span class="text-danger">*</span>
            </label>
            <input
              id="res-first-name"
              v-model="firstName"
              type="text"
              class="form-control form-control-sm"
              :class="{ 'is-invalid': errors.firstName }"
              placeholder="Ej. Juan"
              :disabled="saving"
              required
            />
            <div v-if="errors.firstName" class="invalid-feedback d-block small">
              {{ errors.firstName }}
            </div>
          </div>

          <div class="col-sm-6 col-md-3">
            <label for="res-last-name" class="form-label small fw-semibold mb-1">
              Apellido <span class="text-danger">*</span>
            </label>
            <input
              id="res-last-name"
              v-model="lastName"
              type="text"
              class="form-control form-control-sm"
              :class="{ 'is-invalid': errors.lastName }"
              placeholder="Ej. Pérez"
              :disabled="saving"
              required
            />
            <div v-if="errors.lastName" class="invalid-feedback d-block small">
              {{ errors.lastName }}
            </div>
          </div>

          <div class="col-sm-6 col-md-3">
            <label for="res-dni" class="form-label small fw-semibold mb-1">
              DNI <span class="text-danger">*</span>
            </label>
            <input
              id="res-dni"
              v-model="dni"
              type="text"
              maxlength="8"
              class="form-control form-control-sm"
              :class="{ 'is-invalid': errors.dni }"
              placeholder="7 u 8 dígitos"
              :disabled="saving"
              required
            />
            <div v-if="errors.dni" class="invalid-feedback d-block small">
              {{ errors.dni }}
            </div>
          </div>

          <div class="col-sm-6 col-md-3">
            <label for="res-menu-type" class="form-label small fw-semibold mb-1">
              Menú habitual <span class="text-danger">*</span>
            </label>
            <select
              id="res-menu-type"
              v-model="menuTypeId"
              class="form-select form-select-sm"
              :class="{ 'is-invalid': errors.menuTypeId }"
              :disabled="saving"
              required
            >
              <option value="" disabled>Seleccionar...</option>
              <option v-for="m in menuTypes" :key="m.id" :value="m.id">
                {{ m.name }}
              </option>
            </select>
            <div v-if="errors.menuTypeId" class="invalid-feedback d-block small">
              {{ errors.menuTypeId }}
            </div>
          </div>
        </div>

        <div class="d-flex justify-content-end gap-2 mt-3">
          <button
            type="button"
            class="btn btn-sm btn-outline-secondary"
            :disabled="saving"
            @click="handleCancel"
          >
            Cancelar
          </button>
          <button type="submit" class="btn btn-sm btn-primary" :disabled="saving">
            <span v-if="saving" class="spinner-border spinner-border-sm me-1"></span>
            {{ isEditing ? 'Guardar Cambios' : 'Crear Residente' }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>
