<script setup>
import { ref, computed, watch } from 'vue';
import { listActiveResidents } from '../../services/personnel.js';
import { getTodayApiDate } from '../../utils/dates.js';

const props = defineProps({
  show: {
    type: Boolean,
    default: false,
  },
  loading: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(['close', 'confirm']);

const todayStr = ref(getTodayApiDate());
const startDate = ref(todayStr.value);
const endDate = ref(todayStr.value);

const residents = ref([]);
const loadingResidents = ref(false);
const residentsError = ref('');
const searchQuery = ref('');
const excludedIds = ref(new Set());

watch(
  () => props.show,
  async (isOpen) => {
    if (isOpen) {
      todayStr.value = getTodayApiDate();
      startDate.value = todayStr.value;
      endDate.value = todayStr.value;
      searchQuery.value = '';
      excludedIds.value = new Set();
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
  try {
    residents.value = await listActiveResidents();
  } catch (error) {
    residents.value = [];
    residentsError.value = error?.message || 'No se pudo cargar el listado de residentes.';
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
  });
}
</script>

<template>
  <div
    v-if="show"
    class="modal fade show d-block"
    tabindex="-1"
    role="dialog"
    aria-modal="true"
    aria-labelledby="residentModalTitle"
    style="background-color: rgba(15, 23, 42, 0.55); backdrop-filter: blur(4px); z-index: 1055"
    @click.self="handleClose"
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
                <span class="badge badge-status-authorized">
                  {{ includedCount }} incluidos
                </span>
                <span
                  v-if="excludedIds.size > 0"
                  class="badge badge-status-exception"
                >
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
              <input
                v-model="searchQuery"
                type="text"
                class="form-control form-control-sm"
                placeholder="Buscar residente por apellido, nombre o DNI..."
                :disabled="loading || loadingResidents"
              />
            </div>

            <!-- Lista scrolleable de residentes -->
            <div class="border rounded" style="max-height: 220px; overflow-y: auto; background: var(--surface)">
              <div v-if="loadingResidents" class="text-center py-4 text-secondary small">
                <span
                  class="spinner-border spinner-border-sm me-2 text-primary"
                  role="status"
                ></span>
                Cargando residentes activos...
              </div>

              <div
                v-else-if="residentsError"
                class="text-center py-4 px-3 small"
                role="alert"
              >
                <div class="text-danger fw-semibold mb-2">
                  {{ residentsError }}
                </div>
                <button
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
                    <div>
                      <div
                        class="small fw-semibold"
                        :class="{
                          'text-muted text-decoration-line-through': !isIncluded(r.id),
                        }"
                      >
                        {{ r.last_name }}, {{ r.first_name }}
                      </div>
                      <div class="text-secondary" style="font-size: 0.75rem">
                        DNI: {{ r.dni || 'Sin documento' }}
                      </div>
                    </div>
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
        </div>

        <div class="modal-footer border-top py-2 px-4">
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
        </div>
      </div>
    </div>
  </div>
</template>
