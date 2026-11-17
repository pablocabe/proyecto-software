<script setup>
import { ref, computed, watch, nextTick } from 'vue';
import { listActiveResidents } from '../../services/personnel.js';
import { getTodayApiDate, toDisplayDate } from '../../utils/dates.js';
import { isRetryableApiError, messageForApiError } from '../../utils/httpErrors.js';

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
});

const emit = defineEmits(['close', 'confirm', 'reset-result']);

const modalRef = ref(null);
const todayStr = ref(getTodayApiDate());
const startDate = ref(todayStr.value);
const endDate = ref(todayStr.value);

const residents = ref([]);
const loadingResidents = ref(false);
const residentsError = ref('');
const residentsErrorRetryable = ref(false);
const searchQuery = ref('');
const excludedIds = ref(new Set());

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
    residents.value = await listActiveResidents();
  } catch (error) {
    residents.value = [];
    residentsError.value = messageForApiError(error, 'No se pudo cargar el listado de residentes.');
    residentsErrorRetryable.value = isRetryableApiError(error);
  } finally {
    loadingResidents.value = false;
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
  if (props.loading) return;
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
              Generar Almuerzos para Residentes
            </h5>
            <small class="text-secondary">
              Genera automáticamente los almuerzos autorizados para los médicos residentes activos.
            </small>
          </div>
          <button
            type="button"
            class="btn-close"
            aria-label="Cerrar"
            :disabled="loading"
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

            <!-- Selección y exclusión de residentes -->
            <div class="border rounded p-3">
              <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2">
                <div class="d-flex align-items-center gap-2">
                  <span class="small fw-semibold text-secondary"> RESIDENTES A INCLUIR </span>
                  <span class="badge badge-status-authorized"> {{ includedCount }} incluidos </span>
                  <span v-if="excludedIds.size > 0" class="badge badge-status-exception">
                    {{ excludedIds.size }} excluidos
                  </span>
                </div>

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
                    </div>
                  </li>
                </ul>
              </div>

              <div class="form-text small text-muted mt-2">
                Desmarcá a los residentes que se encuentren de guardia saliente, licencia o no deban
                recibir vianda en este período.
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
              :disabled="loading"
              @click="handleClose"
            >
              Cancelar
            </button>
            <button
              type="button"
              class="btn btn-sm btn-primary"
              :disabled="!startDate || loading || includedCount === 0"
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
