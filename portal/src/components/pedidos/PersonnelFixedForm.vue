<!-- Modal para Alta y Edición de Personal Fijo del sector del Jefe -->
<script setup>
import { ref, watch, computed, nextTick } from 'vue';
import { createPersonnel, updatePersonnel } from '../../services/personnel.js';
import { messageForApiError } from '../../utils/httpErrors.js';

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
    required: true,
  },
  personnelTypeId: {
    type: Number,
    required: true,
  },
  menuTypes: {
    type: Array,
    default: () => [],
  },
});

const emit = defineEmits(['close', 'saved']);

const modalRef = ref(null);
const isEditing = computed(() => !!props.person?.id);

async function focusModal() {
  await nextTick();
  modalRef.value?.focus();
}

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
const errors = ref({
  firstName: '',
  lastName: '',
  dni: '',
  menuTypeId: '',
});

// Regex para nombres: letras, espacios, acentos, diéresis, apóstrofe y guion
const NAME_REGEX = /^[A-Za-zÁÉÍÓÚáéíóúÑñüÜ\s'-]+$/;
const DNI_REGEX = /^\d{7,8}$/;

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
  errors.value = { firstName: '', lastName: '', dni: '', menuTypeId: '' };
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
  let valid = true;
  errors.value = { firstName: '', lastName: '', dni: '', menuTypeId: '' };
  globalError.value = '';

  const fName = firstName.value.trim();
  if (!fName) {
    errors.value.firstName = 'El nombre es obligatorio.';
    valid = false;
  } else if (!NAME_REGEX.test(fName)) {
    errors.value.firstName = 'El nombre solo puede contener letras y espacios.';
    valid = false;
  }

  const lName = lastName.value.trim();
  if (!lName) {
    errors.value.lastName = 'El apellido es obligatorio.';
    valid = false;
  } else if (!NAME_REGEX.test(lName)) {
    errors.value.lastName = 'El apellido solo puede contener letras y espacios.';
    valid = false;
  }

  const d = dni.value.trim();
  if (!d) {
    errors.value.dni = 'El DNI es obligatorio.';
    valid = false;
  } else if (!DNI_REGEX.test(d)) {
    errors.value.dni = 'El DNI debe contener solo números (7 u 8 dígitos).';
    valid = false;
  }

  if (!menuTypeId.value) {
    errors.value.menuTypeId = 'Debés seleccionar un tipo de menú.';
    valid = false;
  }

  return valid;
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
    const status = err?.status;
    const fields = err?.fields;
    const code = err?.code;

    const isDniError =
      status === 409 ||
      code === 'dni_taken' ||
      code === 'jefe_other_sector' ||
      code === 'jefe_same_sector' ||
      fields?.dni === 'dni_taken' ||
      fields?.dni === 'jefe_other_sector' ||
      fields?.dni === 'jefe_same_sector' ||
      (Array.isArray(fields?.dni) &&
        (fields.dni.includes('dni_taken') ||
          fields.dni.includes('jefe_other_sector') ||
          fields.dni.includes('jefe_same_sector')));

    if (isDniError) {
      if (
        code === 'jefe_other_sector' ||
        fields?.dni === 'jefe_other_sector' ||
        (Array.isArray(fields?.dni) && fields.dni.includes('jefe_other_sector'))
      ) {
        errors.value.dni = 'No podés agregar a esta persona porque es jefe de otro sector.';
      } else if (
        code === 'jefe_same_sector' ||
        fields?.dni === 'jefe_same_sector' ||
        (Array.isArray(fields?.dni) && fields.dni.includes('jefe_same_sector'))
      ) {
        errors.value.dni = 'Esta persona ya es jefe de este sector.';
      } else {
        errors.value.dni = 'Ya existe una persona registrada con este DNI.';
      }
    } else if (fields && typeof fields === 'object') {
      if (fields.dni) {
        if (
          fields.dni === 'jefe_other_sector' ||
          (Array.isArray(fields.dni) && fields.dni.includes('jefe_other_sector'))
        ) {
          errors.value.dni = 'No podés agregar a esta persona porque es jefe de otro sector.';
        } else if (
          fields.dni === 'jefe_same_sector' ||
          (Array.isArray(fields.dni) && fields.dni.includes('jefe_same_sector'))
        ) {
          errors.value.dni = 'Esta persona ya es jefe de este sector.';
        } else {
          errors.value.dni = Array.isArray(fields.dni) ? fields.dni[0] : String(fields.dni);
        }
      }
      if (fields.first_name) {
        errors.value.firstName = Array.isArray(fields.first_name)
          ? fields.first_name[0]
          : String(fields.first_name);
      }
      if (fields.last_name) {
        errors.value.lastName = Array.isArray(fields.last_name)
          ? fields.last_name[0]
          : String(fields.last_name);
      }
      if (fields.menu_type_id) {
        errors.value.menuTypeId = Array.isArray(fields.menu_type_id)
          ? fields.menu_type_id[0]
          : String(fields.menu_type_id);
      }
      if (
        !errors.value.dni &&
        !errors.value.firstName &&
        !errors.value.lastName &&
        !errors.value.menuTypeId
      ) {
        globalError.value = messageForApiError(err, 'No se pudo guardar la ficha.');
      }
    } else {
      globalError.value = messageForApiError(
        err,
        isEditing.value
          ? 'No se pudo actualizar la ficha de personal.'
          : 'No se pudo crear la ficha de personal.',
      );
    }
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
