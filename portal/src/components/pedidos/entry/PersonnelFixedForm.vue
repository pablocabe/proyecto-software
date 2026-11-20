<!-- Modal para Alta y Edición de Personal Fijo del sector del Jefe -->
<script setup>
import { ref, watch, computed } from 'vue';
import { useModalFocus } from '../../../composables/useModalFocus.js';
import { createPersonnel, updatePersonnel } from '../../../services/personnel.js';
import {
  emptyPersonnelErrors,
  validatePersonnelFields,
  parsePersonnelApiError,
} from '../../../utils/personnelValidation.js';

const props = defineProps({
  show: {
    type: Boolean,
    default: false,
  },
  person: {
    type: Object,
    default: null, // null = alta; objeto = edición
  },
  sector: {
    type: Object,
    default: null,
  },
  personnelTypeId: {
    type: Number,
    default: null,
  },
  menuTypes: {
    type: Array,
    default: () => [],
  },
});

const emit = defineEmits(['close', 'saved']);

const { modalRef, focusModal } = useModalFocus();
const isEditing = computed(() => !!props.person?.id);

// Campos del formulario
const firstName = ref('');
const lastName = ref('');
const dni = ref('');
const menuTypeId = ref('');

// Estado
const submitting = ref(false);

function handleClose() {
  if (submitting.value) return;
  emit('close');
}
const globalError = ref('');
const errors = ref(emptyPersonnelErrors());

function resetForm() {
  if (props.person) {
    firstName.value = props.person.first_name || '';
    lastName.value = props.person.last_name || '';
    dni.value = props.person.dni || '';
    menuTypeId.value = props.person.menu_type?.id || props.person.menu_type_id || '';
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
  () => props.show,
  (val) => {
    if (val) {
      resetForm();
      focusModal();
    }
  },
);

watch(
  () => props.person,
  () => {
    if (props.show) resetForm();
  },
);

function validate() {
  globalError.value = '';
  const result = validatePersonnelFields({
    firstName: firstName.value,
    lastName: lastName.value,
    dni: dni.value,
    menuTypeId: menuTypeId.value,
  });
  errors.value = result.errors;
  if (!props.personnelTypeId) {
    globalError.value = 'No se pudo identificar el tipo de personal fijo.';
    return false;
  }
  if (!props.sector?.id) {
    globalError.value = 'No hay sector asignado. No se puede guardar el personal.';
    return false;
  }
  return result.valid;
}

async function handleSubmit() {
  if (!validate()) return;

  submitting.value = true;
  globalError.value = '';

  const payload = {
    first_name: firstName.value.trim(),
    last_name: lastName.value.trim(),
    dni: dni.value.trim(),
    personnel_type_id: props.personnelTypeId,
    sector_id: props.sector.id,
    menu_type_id: Number(menuTypeId.value),
    is_active: true,
  };

  try {
    let savedPerson;
    if (isEditing.value) {
      savedPerson = await updatePersonnel(props.person.id, payload);
    } else {
      savedPerson = await createPersonnel(payload);
    }
    emit('saved', { person: savedPerson, isEditing: isEditing.value });
    emit('close');
  } catch (err) {
    const parsed = parsePersonnelApiError(
      err,
      isEditing.value
        ? 'No se pudo actualizar la ficha de personal.'
        : 'No se pudo crear la ficha de personal.',
    );
    errors.value = parsed.fieldErrors;
    globalError.value = parsed.globalError;
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <div
    v-if="show"
    ref="modalRef"
    class="modal fade show d-block"
    tabindex="-1"
    style="background: rgba(0, 0, 0, 0.5)"
    role="dialog"
    aria-modal="true"
    aria-labelledby="personnelFixedModalTitle"
    @keydown.esc="handleClose"
  >
    <div class="modal-dialog modal-dialog-centered">
      <div class="modal-content shadow">
        <div class="modal-header">
          <h5 id="personnelFixedModalTitle" class="modal-title">
            {{ isEditing ? 'Editar Personal Fijo' : 'Nueva Ficha de Personal Fijo' }}
          </h5>
          <button
            type="button"
            class="btn-close"
            :disabled="submitting"
            aria-label="Cerrar"
            @click="handleClose"
          ></button>
        </div>

        <form novalidate @submit.prevent="handleSubmit">
          <div class="modal-body">
            <div v-if="globalError" class="alert alert-danger py-2 mb-3 small">
              {{ globalError }}
            </div>

            <!-- Sector bloqueado al sector del Jefe -->
            <div class="mb-3">
              <label class="form-label text-muted small fw-semibold">Sector asignado</label>
              <div>
                <span class="badge badge-role fs-6">
                  {{ sector?.name || 'Sector actual' }}
                </span>
                <span class="text-muted small ms-2">(No editable)</span>
              </div>
            </div>

            <!-- Tipo de personal fijo fijo -->
            <div class="mb-3">
              <label class="form-label text-muted small fw-semibold">Tipo de personal</label>
              <div>
                <span class="badge badge-neutral small">Personal Fijo</span>
              </div>
            </div>

            <div class="row g-2 mb-3">
              <div class="col-md-6">
                <label for="personnel-first-name" class="form-label fw-semibold small">
                  Nombre <span class="text-danger">*</span>
                </label>
                <input
                  id="personnel-first-name"
                  v-model="firstName"
                  type="text"
                  class="form-control"
                  :class="{ 'is-invalid': errors.firstName }"
                  placeholder="Ej. María"
                  required
                  :disabled="submitting"
                />
                <div v-if="errors.firstName" class="invalid-feedback d-block small">
                  {{ errors.firstName }}
                </div>
              </div>

              <div class="col-md-6">
                <label for="personnel-last-name" class="form-label fw-semibold small">
                  Apellido <span class="text-danger">*</span>
                </label>
                <input
                  id="personnel-last-name"
                  v-model="lastName"
                  type="text"
                  class="form-control"
                  :class="{ 'is-invalid': errors.lastName }"
                  placeholder="Ej. López"
                  required
                  :disabled="submitting"
                />
                <div v-if="errors.lastName" class="invalid-feedback d-block small">
                  {{ errors.lastName }}
                </div>
              </div>
            </div>

            <div class="row g-2 mb-3">
              <div class="col-md-6">
                <label for="personnel-dni" class="form-label fw-semibold small">
                  DNI <span class="text-danger">*</span>
                </label>
                <input
                  id="personnel-dni"
                  v-model="dni"
                  type="text"
                  maxlength="8"
                  class="form-control"
                  :class="{ 'is-invalid': errors.dni }"
                  placeholder="Sin puntos (ej. 25123456)"
                  required
                  :disabled="submitting"
                />
                <div v-if="errors.dni" class="invalid-feedback d-block small">
                  {{ errors.dni }}
                </div>
              </div>

              <div class="col-md-6">
                <label for="personnel-menu-type" class="form-label fw-semibold small">
                  Tipo de menú habitual <span class="text-danger">*</span>
                </label>
                <select
                  id="personnel-menu-type"
                  v-model="menuTypeId"
                  class="form-select"
                  :class="{ 'is-invalid': errors.menuTypeId }"
                  required
                  :disabled="submitting"
                >
                  <option value="" disabled>Seleccionar menú...</option>
                  <option v-for="m in menuTypes" :key="m.id" :value="m.id">
                    {{ m.name }}
                  </option>
                </select>
                <div v-if="errors.menuTypeId" class="invalid-feedback d-block small">
                  {{ errors.menuTypeId }}
                </div>
              </div>
            </div>
          </div>

          <div class="modal-footer">
            <button
              type="button"
              class="btn btn-outline-secondary"
              :disabled="submitting"
              @click="handleClose"
            >
              Cancelar
            </button>
            <button type="submit" class="btn btn-primary" :disabled="submitting">
              <span v-if="submitting" class="spinner-border spinner-border-sm me-1"></span>
              {{ isEditing ? 'Guardar Cambios' : 'Crear Personal Fijo' }}
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>
