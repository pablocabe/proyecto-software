<script setup>
import { ref, computed, watch } from 'vue';
import { useModalFocus } from '../../../composables/useModalFocus.js';
import {
  listActiveResidents,
  listPersonnelTypes,
  deletePersonnel,
} from '../../../services/personnel.js';
import { useFeedbackStore } from '../../../stores/feedback.js';
import { getTodayApiDate } from '../../../utils/dates.js';
import { isRetryableApiError, messageForApiError } from '../../../utils/httpErrors.js';
import { findPersonnelTypeId } from '../../../utils/personnelValidation.js';
import ResidentFormCard from './ResidentFormCard.vue';
import ResidentLunchesResult from './ResidentLunchesResult.vue';
import ResidentSelectionList from './ResidentSelectionList.vue';

const props = defineProps({
  show: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
  result: { type: Object, default: null },
  menuTypes: {
    type: Array,
    default: () => [],
  },
});

const emit = defineEmits(['close', 'confirm', 'reset-result']);

const feedback = useFeedbackStore();
const { modalRef, focusModal } = useModalFocus();

const todayStr = ref(getTodayApiDate());
const startDate = ref(todayStr.value);
const endDate = ref(todayStr.value);

const residents = ref([]);
const residenteTypeId = ref(null);
const loadingResidents = ref(false);
const residentsError = ref('');
const residentsErrorRetryable = ref(false);
const excludedIds = ref(new Set());

const showResidentForm = ref(false);
const editingResident = ref(null);
const residentToDelete = ref(null);
const deletingResident = ref(false);

watch(
  () => props.show,
  async (isOpen) => {
    if (isOpen) {
      todayStr.value = getTodayApiDate();
      startDate.value = todayStr.value;
      endDate.value = todayStr.value;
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
  if (newStart < todayStr.value) startDate.value = todayStr.value;
  if (endDate.value < startDate.value) endDate.value = startDate.value;
});

watch(endDate, (newEnd) => {
  if (newEnd < startDate.value) endDate.value = startDate.value;
});

async function fetchResidents() {
  loadingResidents.value = true;
  residentsError.value = '';
  residentsErrorRetryable.value = false;
  try {
    if (!residenteTypeId.value) {
      const types = await listPersonnelTypes();
      residenteTypeId.value = findPersonnelTypeId(types, 'residente');
    }
    residents.value = await listActiveResidents({ residentTypeId: residenteTypeId.value });
    const validIds = new Set(residents.value.map((r) => r.id));
    excludedIds.value = new Set(Array.from(excludedIds.value).filter((id) => validIds.has(id)));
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
  residentToDelete.value = null;
  showResidentForm.value = true;
}

function openEditResident(resident) {
  editingResident.value = resident;
  residentToDelete.value = null;
  showResidentForm.value = true;
}

function closeResidentForm() {
  showResidentForm.value = false;
  editingResident.value = null;
}

async function handleResidentSaved({ isEditing }) {
  feedback.success(
    isEditing
      ? 'Ficha de residente actualizada correctamente.'
      : 'Residente dado de alta exitosamente.',
  );
  closeResidentForm();
  await fetchResidents();
}

function promptDeleteResident(resident) {
  closeResidentForm();
  residentToDelete.value = resident;
}

async function confirmDeleteResident() {
  if (deletingResident.value || !residentToDelete.value) return;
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

const includedCount = computed(
  () => residents.value.filter((r) => !excludedIds.value.has(r.id)).length,
);

function toggleResident(id) {
  const next = new Set(excludedIds.value);
  if (next.has(id)) next.delete(id);
  else next.add(id);
  excludedIds.value = next;
}

function includeAll() {
  excludedIds.value = new Set();
}

function excludeAll() {
  excludedIds.value = new Set(residents.value.map((r) => r.id));
}

function handleClose() {
  if (props.loading || deletingResident.value) return;
  emit('close');
}

function handleConfirm() {
  if (!startDate.value || props.loading) return;
  const currentIds = new Set(residents.value.map((r) => r.id));
  const cleanExcludedIds = Array.from(excludedIds.value).filter((id) => currentIds.has(id));
  emit('confirm', {
    startDate: startDate.value,
    endDate: endDate.value || startDate.value,
    excludedPersonIds: cleanExcludedIds,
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
            :disabled="loading || deletingResident"
            @click="handleClose"
          ></button>
        </div>

        <div class="modal-body py-3 px-4">
          <ResidentLunchesResult v-if="result" :result="result" />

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

            <ResidentSelectionList
              :residents="residents"
              :excluded-ids="excludedIds"
              :included-count="includedCount"
              :loading="loading"
              :loading-residents="loadingResidents"
              :residents-error="residentsError"
              :residents-error-retryable="residentsErrorRetryable"
              :resident-to-delete="residentToDelete"
              :deleting-resident="deletingResident"
              @create="openCreateResident"
              @include-all="includeAll"
              @exclude-all="excludeAll"
              @toggle="toggleResident"
              @edit="openEditResident"
              @prompt-delete="promptDeleteResident"
              @confirm-delete="confirmDeleteResident"
              @cancel-delete="residentToDelete = null"
              @retry="fetchResidents"
            >
              <template #form>
                <ResidentFormCard
                  v-if="showResidentForm"
                  :resident="editingResident"
                  :residente-type-id="residenteTypeId"
                  :menu-types="menuTypes"
                  @cancel="closeResidentForm"
                  @saved="handleResidentSaved"
                />
              </template>
            </ResidentSelectionList>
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
              :disabled="loading || deletingResident"
              @click="handleClose"
            >
              Cancelar
            </button>
            <button
              type="button"
              class="btn btn-sm btn-primary"
              :disabled="!startDate || loading || includedCount === 0 || deletingResident"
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
