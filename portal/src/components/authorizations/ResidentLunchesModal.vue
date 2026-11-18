<script setup>
import { ref, computed, watch, nextTick } from 'vue';
import {
  listActiveResidents,
  listPersonnelTypes,
  createPersonnel,
  updatePersonnel,
  deletePersonnel,
} from '../../services/personnel.js';
import { useFeedbackStore } from '../../stores/feedback.js';
import { getTodayApiDate, toDisplayDate } from '../../utils/dates.js';
import { isRetryableApiError, messageForApiError } from '../../utils/httpErrors.js';
import {
  emptyPersonnelErrors,
  validatePersonnelFields,
  parsePersonnelApiError,
} from '../../utils/personnelValidation.js';

const props = defineProps({
  show: {
    type: Boolean,
    default: false,
  },
  loading: {
    type: Boolean,
    default: false,
  },
  result: {
    type: Object,
    default: null,
  },
  menuTypes: {
    type: Array,
    default: () => [
      { id: 1, name: 'General' },
      { id: 2, name: 'Vegetariano' },
      { id: 3, name: 'Celiaco' },
    ],
  },
});

const emit = defineEmits(['close', 'confirm', 'reset-result']);

const feedback = useFeedbackStore();

const modalRef = ref(null);
const todayStr = ref(getTodayApiDate());
const startDate = ref(todayStr.value);
const endDate = ref(todayStr.value);

const residents = ref([]);
const residenteTypeId = ref(null);
const loadingResidents = ref(false);
const residentsError = ref('');
const residentsErrorRetryable = ref(false);
const searchQuery = ref('');
const excludedIds = ref(new Set());

// Gestión de ficha de Residente (Alta / Edición / Baja)
const showResidentForm = ref(false);
const editingResident = ref(null);
const firstName = ref('');
const lastName = ref('');
const dni = ref('');
const menuTypeId = ref('');
const savingResident = ref(false);
const formGlobalError = ref('');
const formErrors = ref(emptyPersonnelErrors());

const residentToDelete = ref(null);
const deletingResident = ref(false);

async function focusModal() {
  await nextTick();
  modalRef.value?.focus();
}

watch(
  () => props.show,
  async (isOpen) => {
    if (isOpen) {
      todayStr.value = getTodayApiDate();
      startDate.value = todayStr.value;
      endDate.value = todayStr.value;
      searchQuery.value = '';
      excludedIds.value = new Set();
      showResidentForm.value = false;
      editingResident.value = null;
      residentToDelete.value = null;
      focusModal();
      await fetchResidents();
    }
  },
);

watch(startDate, (newStart) => {
  if (newStart < todayStr.value) {
    startDate.value = todayStr.value;
  }
  if (endDate.value < startDate.value) {
    endDate.value = startDate.value;
  }
});

watch(endDate, (newEnd) => {
  if (newEnd < startDate.value) {
    endDate.value = startDate.value;
  }
});

async function fetchResidents() {
  loadingResidents.value = true;
  residentsError.value = '';
  residentsErrorRetryable.value = false;
  try {
    const [types, activeList] = await Promise.all([listPersonnelTypes(), listActiveResidents()]);
    const resType = types.find((t) => (t.name || '').toLowerCase() === 'residente');
    if (resType) {
      residenteTypeId.value = resType.id;
    }
    residents.value = activeList;
  } catch (error) {
    residents.value = [];
    residentsError.value = messageForApiError(error, 'No se pudo cargar el listado de residentes.');
    residentsErrorRetryable.value = isRetryableApiError(error);
  } finally {
    loadingResidents.value = false;
  }
}

function openCreateResident() {
  editingResident.value = null;
  firstName.value = '';
  lastName.value = '';
  dni.value = '';
  menuTypeId.value = props.menuTypes?.[0]?.id || 1;
  formGlobalError.value = '';
  formErrors.value = emptyPersonnelErrors();
  residentToDelete.value = null;
  showResidentForm.value = true;
}

function openEditResident(resident) {
  editingResident.value = resident;
  firstName.value = resident.first_name || '';
  lastName.value = resident.last_name || '';
  dni.value = resident.dni || '';
  menuTypeId.value =
    resident.menu_type?.id || resident.menu_type_id || props.menuTypes?.[0]?.id || 1;
  formGlobalError.value = '';
  formErrors.value = emptyPersonnelErrors();
  residentToDelete.value = null;
  showResidentForm.value = true;
}

function cancelResidentForm() {
  if (savingResident.value) return;
  showResidentForm.value = false;
  editingResident.value = null;
  formGlobalError.value = '';
  formErrors.value = emptyPersonnelErrors();
}

function validateResidentForm() {
  formGlobalError.value = '';
  const { valid, errors } = validatePersonnelFields({
    firstName: firstName.value,
    lastName: lastName.value,
    dni: dni.value,
    menuTypeId: menuTypeId.value,
  });
  formErrors.value = errors;

  if (!residenteTypeId.value) {
    formGlobalError.value = 'No se pudo identificar el tipo de personal Residente.';
    return false;
  }

  return valid;
}

async function handleSaveResident() {
  if (!validateResidentForm()) return;

  savingResident.value = true;
  formGlobalError.value = '';

  const payload = {
    first_name: firstName.value.trim(),
    last_name: lastName.value.trim(),
    dni: dni.value.trim(),
    personnel_type_id: Number(residenteTypeId.value),
    sector_id: null,
    menu_type_id: Number(menuTypeId.value),
    is_active: true,
  };

  try {
    if (editingResident.value?.id) {
      await updatePersonnel(editingResident.value.id, payload);
      feedback.success('Ficha de residente actualizada correctamente.');
    } else {
      await createPersonnel(payload);
      feedback.success('Residente dado de alta exitosamente.');
    }
    showResidentForm.value = false;
    editingResident.value = null;
    await fetchResidents();
  } catch (err) {
    const parsed = parsePersonnelApiError(
      err,
      editingResident.value
        ? 'No se pudo actualizar la ficha del residente.'
        : 'No se pudo dar de alta al residente.',
    );
    formErrors.value = parsed.fieldErrors;
    formGlobalError.value = parsed.globalError;
  } finally {
    savingResident.value = false;
  }
}

function promptDeleteResident(resident) {
  showResidentForm.value = false;
  editingResident.value = null;
  residentToDelete.value = resident;
}

async function confirmDeleteResident() {
  if (!residentToDelete.value) return;
  deletingResident.value = true;
  try {
    const targetId = residentToDelete.value.id;
    await deletePersonnel(targetId);
    const next = new Set(excludedIds.value);
    next.delete(targetId);
    excludedIds.value = next;
    residentToDelete.value = null;
    feedback.success('Ficha de residente dada de baja exitosamente.');
    await fetchResidents();
  } catch (err) {
    feedback.error(messageForApiError(err, 'No se pudo dar de baja al residente.'));
  } finally {
    deletingResident.value = false;
  }
}

const filteredResidents = computed(() => {
  const q = searchQuery.value.trim().toLowerCase();
  if (!q) return residents.value;
  return residents.value.filter(
    (r) =>
      `${r.last_name || ''} ${r.first_name || ''}`.toLowerCase().includes(q) ||
      (r.dni || '').includes(q),
  );
});

const includedCount = computed(() => residents.value.length - excludedIds.value.size);

function isIncluded(id) {
  return !excludedIds.value.has(id);
}

function toggleResident(id) {
  const next = new Set(excludedIds.value);
  if (next.has(id)) {
    next.delete(id);
  } else {
    next.add(id);
  }
  excludedIds.value = next;
}

function includeAll() {
  excludedIds.value = new Set();
}

function excludeAll() {
  excludedIds.value = new Set(residents.value.map((r) => r.id));
}

function handleClose() {
  if (props.loading || savingResident.value || deletingResident.value) return;
  emit('close');
}

function handleConfirm() {
  if (!startDate.value || props.loading) return;

  emit('confirm', {
    startDate: startDate.value,
    endDate: endDate.value || startDate.value,
    excludedPersonIds: Array.from(excludedIds.value),
    includedCount: includedCount.value,
  });
}
</script>

<template>
  <div
    v-if="show"
    ref="modalRef"
    class="modal fade show d-block"
    tabindex="-1"
    role="dialog"
    aria-modal="true"
    aria-labelledby="residentModalTitle"
    style="background-color: rgba(15, 23, 42, 0.55); backdrop-filter: blur(4px); z-index: 1055"
    @click.self="handleClose"
    @keydown.esc="handleClose"
  >
    <div
      class="modal-dialog modal-dialog-centered modal-dialog-scrollable modal-lg"
      role="document"
    >
      <div class="modal-content border-0 shadow">
        <div class="modal-header border-bottom py-3 px-4">
          <div>
            <h5 id="residentModalTitle" class="modal-title fw-bold mb-0">
              Gestión y Almuerzos de Residentes
            </h5>
            <small class="text-secondary">
              Administrá el padrón de residentes activos y generá sus almuerzos pre-autorizados.
            </small>
          </div>
          <button
            type="button"
            class="btn-close"
            aria-label="Cerrar"
            :disabled="loading || savingResident || deletingResident"
            @click="handleClose"
          ></button>
        </div>

        <div class="modal-body py-3 px-4">
          <template v-if="result">
            <div class="alert alert-success d-flex align-items-center justify-content-between mb-3">
              <div>
                <div class="fw-bold">{{ result.message || 'Proceso finalizado.' }}</div>
                <div class="small mt-1">
                  Almuerzos generados y autorizados:
                  <strong>{{ result.generated_count ?? 0 }}</strong> · Omitidos:
                  <strong>{{ result.omitted_count ?? (result.omitted?.length || 0) }}</strong>
                </div>
              </div>
            </div>

            <div
              v-if="result.omitted && result.omitted.length > 0"
              class="card border-warning-subtle shadow-sm"
            >
              <div
                class="card-header bg-warning-subtle text-warning-emphasis py-2 px-3 small fw-bold"
              >
                Detalle de residentes omitidos ({{ result.omitted.length }})
              </div>
              <div class="table-responsive" style="max-height: 260px; overflow-y: auto">
                <table class="table table-sm table-hover align-middle mb-0 small">
                  <thead class="border-bottom">
                    <tr class="text-secondary text-uppercase" style="font-size: 0.72rem">
                      <th scope="col" class="ps-3">Residente</th>
                      <th scope="col">Fecha</th>
                      <th scope="col" class="pe-3">Motivo</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr
                      v-for="(item, idx) in result.omitted"
                      :key="`${item.person_id || idx}-${item.date || idx}`"
                    >
                      <td class="ps-3 fw-semibold">{{ item.person_name || 'Residente' }}</td>
                      <td class="font-monospace">
                        {{ item.date ? toDisplayDate(item.date) : '-' }}
                      </td>
                      <td class="pe-3 text-muted">{{ item.reason || 'Omitido' }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </template>

          <template v-else>
            <!-- Rango de fechas -->
            <div class="row g-3 mb-3">
              <div class="col-sm-6">
                <label for="residentStartDate" class="form-label small fw-semibold text-secondary">
                  FECHA DESDE
                </label>
                <input
                  id="residentStartDate"
                  v-model="startDate"
                  type="date"
                  class="form-control"
                  :min="todayStr"
                  :disabled="loading"
                  required
                />
              </div>
              <div class="col-sm-6">
                <label for="residentEndDate" class="form-label small fw-semibold text-secondary">
                  FECHA HASTA
                </label>
                <input
                  id="residentEndDate"
                  v-model="endDate"
                  type="date"
                  class="form-control"
                  :min="startDate || todayStr"
                  :disabled="loading"
                  required
                />
              </div>
            </div>

            <!-- Selección, alta y edición de residentes -->
            <div class="border rounded p-3">
              <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                <div class="d-flex align-items-center gap-2 flex-wrap">
                  <span class="small fw-semibold text-secondary"> RESIDENTES A INCLUIR </span>
                  <span class="badge badge-status-authorized"> {{ includedCount }} incluidos </span>
                  <span v-if="excludedIds.size > 0" class="badge badge-status-exception">
                    {{ excludedIds.size }} excluidos
                  </span>
                </div>

                <div class="d-flex align-items-center gap-2 flex-wrap">
                  <button
                    type="button"
                    class="btn btn-primary btn-sm"
                    :disabled="loading || loadingResidents || savingResident"
                    @click="openCreateResident"
                  >
                    + Nuevo Residente
                  </button>
                  <div class="btn-group btn-group-sm">
                    <button
                      type="button"
                      class="btn btn-outline-secondary btn-sm"
                      :disabled="loading || excludedIds.size === 0"
                      @click="includeAll"
                    >
                      Incluir todos
                    </button>
                    <button
                      type="button"
                      class="btn btn-outline-secondary btn-sm"
                      :disabled="loading || excludedIds.size === residents.length"
                      @click="excludeAll"
                    >
                      Excluir todos
                    </button>
                  </div>
                </div>
              </div>

              <!-- Formulario inline de Alta / Modificación de Ficha de Residente -->
              <div
                v-if="showResidentForm"
                class="card border shadow-sm mb-3"
                style="background: var(--surface)"
              >
                <div class="card-body p-3">
                  <div class="d-flex justify-content-between align-items-center mb-2">
                    <div class="d-flex align-items-center gap-2">
                      <h6 class="fw-bold mb-0">
                        {{
                          editingResident
                            ? 'Modificar Ficha de Residente'
                            : 'Nueva Ficha de Residente'
                        }}
                      </h6>
                      <span class="badge badge-role small"
                        >Residente rotativo · Sin sector fijo</span
                      >
                    </div>
                    <button
                      type="button"
                      class="btn-close btn-sm"
                      aria-label="Cerrar formulario"
                      :disabled="savingResident"
                      @click="cancelResidentForm"
                    ></button>
                  </div>

                  <div v-if="formGlobalError" class="alert alert-danger py-2 mb-2 small">
                    {{ formGlobalError }}
                  </div>

                  <form novalidate @submit.prevent="handleSaveResident">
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
                          :class="{ 'is-invalid': formErrors.firstName }"
                          placeholder="Ej. Juan"
                          :disabled="savingResident"
                          required
                        />
                        <div v-if="formErrors.firstName" class="invalid-feedback d-block small">
                          {{ formErrors.firstName }}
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
                          :class="{ 'is-invalid': formErrors.lastName }"
                          placeholder="Ej. Pérez"
                          :disabled="savingResident"
                          required
                        />
                        <div v-if="formErrors.lastName" class="invalid-feedback d-block small">
                          {{ formErrors.lastName }}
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
                          :class="{ 'is-invalid': formErrors.dni }"
                          placeholder="7 u 8 dígitos"
                          :disabled="savingResident"
                          required
                        />
                        <div v-if="formErrors.dni" class="invalid-feedback d-block small">
                          {{ formErrors.dni }}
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
                          :class="{ 'is-invalid': formErrors.menuTypeId }"
                          :disabled="savingResident"
                          required
                        >
                          <option value="" disabled>Seleccionar...</option>
                          <option v-for="m in menuTypes" :key="m.id" :value="m.id">
                            {{ m.name }}
                          </option>
                        </select>
                        <div v-if="formErrors.menuTypeId" class="invalid-feedback d-block small">
                          {{ formErrors.menuTypeId }}
                        </div>
                      </div>
                    </div>

                    <div class="d-flex justify-content-end gap-2 mt-3">
                      <button
                        type="button"
                        class="btn btn-sm btn-outline-secondary"
                        :disabled="savingResident"
                        @click="cancelResidentForm"
                      >
                        Cancelar
                      </button>
                      <button
                        type="submit"
                        class="btn btn-sm btn-primary"
                        :disabled="savingResident"
                      >
                        <span
                          v-if="savingResident"
                          class="spinner-border spinner-border-sm me-1"
                        ></span>
                        {{ editingResident ? 'Guardar Cambios' : 'Crear Residente' }}
                      </button>
                    </div>
                  </form>
                </div>
              </div>

              <!-- Confirmación inline para dar de baja a un residente -->
              <div
                v-if="residentToDelete"
                class="alert alert-warning d-flex flex-wrap justify-content-between align-items-center gap-2 py-2 px-3 mb-2 small"
              >
                <div>
                  ¿Confirmás dar de baja la ficha del residente
                  <strong
                    >{{ residentToDelete.last_name }}, {{ residentToDelete.first_name }}</strong
                  >
                  (DNI {{ residentToDelete.dni }})?
                </div>
                <div class="d-flex gap-2">
                  <button
                    type="button"
                    class="btn btn-sm btn-outline-secondary py-0"
                    :disabled="deletingResident"
                    @click="residentToDelete = null"
                  >
                    Cancelar
                  </button>
                  <button
                    type="button"
                    class="btn btn-sm btn-danger py-0"
                    :disabled="deletingResident"
                    @click="confirmDeleteResident"
                  >
                    <span
                      v-if="deletingResident"
                      class="spinner-border spinner-border-sm me-1"
                    ></span>
                    Confirmar baja
                  </button>
                </div>
              </div>

              <!-- Buscador rápido dentro del modal -->
              <div class="mb-2">
                <label for="residentSearchInput" class="visually-hidden">
                  Buscar residente por apellido, nombre o DNI
                </label>
                <input
                  id="residentSearchInput"
                  v-model="searchQuery"
                  type="text"
                  class="form-control form-control-sm"
                  placeholder="Buscar residente por apellido, nombre o DNI..."
                  aria-label="Buscar residente por apellido, nombre o DNI"
                  :disabled="loading || loadingResidents"
                />
              </div>

              <!-- Lista scrolleable de residentes -->
              <div
                class="border rounded"
                style="max-height: 220px; overflow-y: auto; background: var(--surface)"
              >
                <div v-if="loadingResidents" class="text-center py-4 text-secondary small">
                  <span
                    class="spinner-border spinner-border-sm me-2 text-primary"
                    role="status"
                  ></span>
                  Cargando residentes activos...
                </div>

                <div v-else-if="residentsError" class="text-center py-4 px-3 small" role="alert">
                  <div class="text-danger fw-semibold mb-2">
                    {{ residentsError }}
                  </div>
                  <button
                    v-if="residentsErrorRetryable"
                    type="button"
                    class="btn btn-sm btn-outline-primary"
                    :disabled="loading"
                    @click="fetchResidents"
                  >
                    Reintentar
                  </button>
                </div>

                <div v-else-if="residents.length === 0" class="text-center py-4 text-muted small">
                  No se encontraron residentes activos registrados en el sistema.
                </div>

                <div
                  v-else-if="filteredResidents.length === 0"
                  class="text-center py-4 text-muted small"
                >
                  No hay residentes que coincidan con la búsqueda.
                </div>

                <ul v-else class="list-group list-group-flush">
                  <li
                    v-for="r in filteredResidents"
                    :key="r.id"
                    class="list-group-item list-group-item-action d-flex align-items-center justify-content-between py-2 px-3"
                    style="cursor: pointer"
                    @click="toggleResident(r.id)"
                  >
                    <div class="d-flex align-items-center gap-2">
                      <input
                        :id="`resident-check-${r.id}`"
                        type="checkbox"
                        class="form-check-input mt-0"
                        :checked="isIncluded(r.id)"
                        @click.stop="toggleResident(r.id)"
                      />
                      <label
                        :for="`resident-check-${r.id}`"
                        class="mb-0"
                        style="cursor: pointer"
                        @click.stop
                      >
                        <span
                          class="d-block small fw-semibold"
                          :class="{
                            'text-muted text-decoration-line-through': !isIncluded(r.id),
                          }"
                        >
                          {{ r.last_name }}, {{ r.first_name }}
                        </span>
                        <span class="d-block text-secondary" style="font-size: 0.75rem">
                          DNI: {{ r.dni || 'Sin documento' }}
                        </span>
                      </label>
                    </div>

                    <div class="d-flex align-items-center gap-2">
                      <span
                        v-if="r.menu_type?.name"
                        class="badge badge-meal small"
                        style="font-size: 0.75rem"
                      >
                        {{ r.menu_type.name }}
                      </span>
                      <span
                        v-if="isIncluded(r.id)"
                        class="badge badge-status-authorized small"
                        style="font-size: 0.72rem"
                      >
                        Incluido
                      </span>
                      <span
                        v-else
                        class="badge badge-status-pending small"
                        style="font-size: 0.72rem"
                      >
                        Excluido
                      </span>

                      <div class="btn-group btn-group-sm ms-1" @click.stop>
                        <button
                          type="button"
                          class="btn btn-outline-primary btn-sm py-0 px-2"
                          title="Editar ficha del residente"
                          aria-label="Editar ficha del residente"
                          :disabled="loading || savingResident || deletingResident"
                          @click.stop="openEditResident(r)"
                        >
                          Editar
                        </button>
                        <button
                          type="button"
                          class="btn btn-outline-danger btn-sm py-0 px-2"
                          title="Dar de baja al residente"
                          aria-label="Dar de baja al residente"
                          :disabled="loading || savingResident || deletingResident"
                          @click.stop="promptDeleteResident(r)"
                        >
                          &times;
                        </button>
                      </div>
                    </div>
                  </li>
                </ul>
              </div>

              <div class="form-text small text-muted mt-2">
                Podés dar de alta o editar fichas de residentes, o desmarcar a quienes se encuentren
                de licencia o no deban recibir almuerzo en este período.
              </div>
            </div>
          </template>
        </div>

        <div class="modal-footer border-top py-2 px-4">
          <template v-if="result">
            <button
              type="button"
              class="btn btn-sm btn-outline-secondary"
              @click="emit('reset-result')"
            >
              Generar otro período
            </button>
            <button type="button" class="btn btn-sm btn-primary" @click="handleClose">
              Cerrar
            </button>
          </template>
          <template v-else>
            <button
              type="button"
              class="btn btn-sm btn-outline-secondary"
              :disabled="loading || savingResident || deletingResident"
              @click="handleClose"
            >
              Cancelar
            </button>
            <button
              type="button"
              class="btn btn-sm btn-primary"
              :disabled="
                !startDate || loading || includedCount === 0 || savingResident || deletingResident
              "
              @click="handleConfirm"
            >
              <span
                v-if="loading"
                class="spinner-border spinner-border-sm me-1"
                role="status"
                aria-hidden="true"
              ></span>
              Generar Almuerzos ({{ includedCount }})
            </button>
          </template>
        </div>
      </div>
    </div>
  </div>
</template>
