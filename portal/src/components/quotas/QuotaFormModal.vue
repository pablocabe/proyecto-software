<script setup>
import { ref, computed, watch } from 'vue';
import { useModalFocus } from '../../composables/useModalFocus.js';
import { readPaginated } from '../../services/pagination.js';
import { listQuotas } from '../../services/quotas.js';

const props = defineProps({
  show: {
    type: Boolean,
    default: false,
  },
  quota: {
    type: Object,
    default: null,
  },
  loading: {
    type: Boolean,
    default: false,
  },
  sectors: {
    type: Array,
    default: () => [],
  },
  mealTypes: {
    type: Array,
    default: () => [],
  },
  existingQuotas: {
    type: Array,
    default: () => [],
  },
  errorMessage: {
    type: String,
    default: '',
  },
});

const emit = defineEmits(['close', 'confirm', 'clear-error']);

const { modalRef, focusModal } = useModalFocus();
const sectorId = ref('');
const selectedMealTypeIds = ref([]);
const editMealTypeId = ref('');
const amount = ref(10);
const sectorQuotas = ref([]);

const isEditing = computed(() => Boolean(props.quota && props.quota.id));

// Comidas que YA tienen cupo asignado para el sector seleccionado actualmente
const occupiedMealIdsForSector = computed(() => {
  if (!sectorId.value) return new Set();
  const currentQuotaId = props.quota?.id;
  const set = new Set();
  const combined = [...props.existingQuotas, ...sectorQuotas.value];
  for (const q of combined) {
    if (q.sector_id === Number(sectorId.value)) {
      // Si estamos editando este mismo registro, no nos auto-bloqueamos
      if (isEditing.value && q.id === currentQuotaId) {
        continue;
      }
      set.add(q.meal_type_id);
    }
  }
  return set;
});

// Comidas verdaderamente disponibles para asignar (filtra las que ya existen en el sector)
const availableMealTypes = computed(() => {
  return props.mealTypes.filter((m) => !occupiedMealIdsForSector.value.has(m.id));
});

const editingMealTypes = computed(() => {
  if (!isEditing.value) return availableMealTypes.value;
  const currentMeal = props.mealTypes.find((m) => m.id === Number(editMealTypeId.value));
  const options = [...availableMealTypes.value];
  if (currentMeal && !options.some((m) => m.id === currentMeal.id)) {
    options.unshift(currentMeal);
  }
  return options;
});

async function fetchSectorQuotas(targetSectorId) {
  if (!targetSectorId) {
    sectorQuotas.value = [];
    return;
  }
  try {
    const parsed = readPaginated(
      await listQuotas({ sectorId: Number(targetSectorId), perPage: 20 }),
    );
    sectorQuotas.value = parsed.items;
    if (!isEditing.value) {
      selectedMealTypeIds.value = availableMealTypes.value.map((m) => m.id);
    }
  } catch {
    sectorQuotas.value = [];
  }
}

// Inicialización al abrir el modal o recibir un cupo a editar
watch(
  [() => props.show, () => props.quota],
  async ([isOpen, q]) => {
    if (!isOpen) return;
    focusModal();
    if (q && q.id) {
      sectorId.value = q.sector_id;
      editMealTypeId.value = q.meal_type_id;
      amount.value = q.amount;
      await fetchSectorQuotas(q.sector_id);
    } else {
      sectorId.value = props.sectors[0]?.id || '';
      selectedMealTypeIds.value = availableMealTypes.value.map((m) => m.id);
      amount.value = 10;
      await fetchSectorQuotas(sectorId.value);
    }
  },
  { immediate: true },
);

// Al cambiar el sector en modo alta, actualizar las comidas disponibles
watch(sectorId, async (newSectorId) => {
  if (!props.show) return;
  await fetchSectorQuotas(newSectorId);
  if (!isEditing.value) {
    selectedMealTypeIds.value = availableMealTypes.value.map((m) => m.id);
  }
});

const amountError = computed(() => {
  const num = Number(amount.value);
  if (amount.value === '' || amount.value === null || Number.isNaN(num)) {
    return 'Ingresá una cantidad válida.';
  }
  if (!Number.isInteger(num) || num < 1 || num > 999) {
    return 'La cantidad debe ser un número entero entre 1 y 999.';
  }
  return '';
});

function toggleMeal(id) {
  if (isEditing.value || props.loading) return;
  const idx = selectedMealTypeIds.value.indexOf(id);
  if (idx >= 0) {
    if (selectedMealTypeIds.value.length > 1) {
      selectedMealTypeIds.value.splice(idx, 1);
    }
  } else {
    selectedMealTypeIds.value.push(id);
  }
}

function selectAll(state) {
  if (isEditing.value || props.loading) return;
  if (state) {
    selectedMealTypeIds.value = availableMealTypes.value.map((m) => m.id);
  } else if (availableMealTypes.value.length > 0) {
    selectedMealTypeIds.value = [availableMealTypes.value[0].id];
  }
}

function handleClose() {
  if (props.loading) return;
  emit('close');
}

function handleConfirm() {
  if (!sectorId.value || Boolean(amountError.value) || props.loading) return;

  if (isEditing.value) {
    emit('confirm', {
      id: props.quota.id,
      sectorId: Number(sectorId.value),
      mealTypeId: Number(editMealTypeId.value),
      amount: Number(amount.value),
    });
  } else {
    const validMealIds = selectedMealTypeIds.value.filter((id) =>
      availableMealTypes.value.some((m) => m.id === id),
    );
    if (validMealIds.length === 0) return;
    emit('confirm', {
      sectorId: Number(sectorId.value),
      mealTypeIds: validMealIds,
      amount: Number(amount.value),
    });
  }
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
    aria-labelledby="quotaModalTitle"
    style="background-color: rgba(15, 23, 42, 0.55); backdrop-filter: blur(4px); z-index: 1055"
    @click.self="handleClose"
    @keydown.esc="handleClose"
  >
    <div class="modal-dialog modal-dialog-centered" role="document">
      <div class="modal-content border-0 shadow">
        <!-- Header minimalista y sobrio -->
        <div class="modal-header border-bottom py-3 px-4">
          <div class="d-flex align-items-center gap-2">
            <span class="p-2 rounded-circle border d-inline-flex icon-accent">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                width="16"
                height="16"
                fill="currentColor"
                viewBox="0 0 16 16"
              >
                <path
                  d="M8 0a8 8 0 1 0 0 16A8 8 0 0 0 8 0zm1 1.05A7 7 0 0 1 14.95 7H9V1.05zM8 2a6 6 0 0 0-6 6h6V2zm-7 7a7 7 0 0 1 6-6.95V8H1a6.97 6.97 0 0 1 0 1zm1 1h6v6a6.97 6.97 0 0 1-6-6zm7 0h5.95A7 7 0 0 1 9 14.95V10z"
                />
              </svg>
            </span>
            <h5 id="quotaModalTitle" class="modal-title fw-bold mb-0">
              {{ isEditing ? 'Modificar Cupo' : 'Asignar Cupo de Comida' }}
            </h5>
          </div>
          <button
            type="button"
            class="btn-close"
            aria-label="Cerrar"
            :disabled="loading"
            @click="handleClose"
          ></button>
        </div>

        <div class="modal-body p-4">
          <!-- Alerta de Error en línea -->
          <div
            v-if="errorMessage"
            class="alert alert-danger alert-dismissible d-flex align-items-center gap-2 mb-3 shadow-sm fade show"
            role="alert"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="18"
              height="18"
              fill="currentColor"
              class="flex-shrink-0"
              viewBox="0 0 16 16"
            >
              <path
                d="M7.938 2.016A.13.13 0 0 1 8.002 2a.13.13 0 0 1 .063.016.146.146 0 0 1 .054.057l6.857 11.667c.036.06.035.124.002.183a.163.163 0 0 1-.054.06.145.145 0 0 1-.066.017H1.146a.145.145 0 0 1-.066-.017.163.163 0 0 1-.054-.06.176.176 0 0 1 .002-.183L7.884 2.073a.147.147 0 0 1 .054-.057zm1.044-.45a1.13 1.13 0 0 0-1.96 0L.165 13.233c-.457.778.091 1.767.98 1.767h13.713c.889 0 1.438-.99.98-1.767L8.982 1.566z"
              />
              <path
                d="M7.002 12a1 1 0 1 1 2 0 1 1 0 0 1-2 0zM7.1 5.995a.905.905 0 1 1 1.8 0l-.35 3.507a.552.552 0 0 1-1.1 0L7.1 5.995z"
              />
            </svg>
            <div class="flex-grow-1 small">{{ errorMessage }}</div>
            <button
              type="button"
              class="btn-close"
              aria-label="Cerrar alerta"
              @click="emit('clear-error')"
            ></button>
          </div>

          <!-- Sector -->
          <div class="mb-3">
            <label for="quotaSectorSelect" class="form-label small fw-semibold text-secondary">
              SECTOR
            </label>
            <select
              id="quotaSectorSelect"
              v-model="sectorId"
              class="form-select"
              :disabled="loading || isEditing"
              required
            >
              <option value="" disabled>Seleccione un sector...</option>
              <option v-for="sec in sectors" :key="sec.id" :value="sec.id">
                {{ sec.name }}
              </option>
            </select>
          </div>

          <!-- Edición: una comida -->
          <div v-if="isEditing" class="mb-3">
            <label for="quotaEditMealSelect" class="form-label small fw-semibold text-secondary">
              TIPO DE COMIDA
            </label>
            <select
              id="quotaEditMealSelect"
              v-model="editMealTypeId"
              class="form-select"
              :disabled="loading"
              required
            >
              <option v-for="m in editingMealTypes" :key="m.id" :value="m.id">
                {{ m.name }}
              </option>
            </select>
          </div>

          <!-- Alta: varias comidas en fieldset -->
          <fieldset v-else class="mb-3 border-0 p-0 m-0">
            <div class="d-flex justify-content-between align-items-center mb-2">
              <legend
                class="form-label small fw-semibold text-secondary mb-0 float-none w-auto p-0"
              >
                COMIDAS DISPONIBLES
              </legend>
              <div v-if="availableMealTypes.length > 1" class="small">
                <button
                  type="button"
                  class="btn btn-link btn-sm p-0 text-decoration-none me-2 fw-semibold"
                  :disabled="loading"
                  @click="selectAll(true)"
                >
                  Marcar libres ({{ availableMealTypes.length }})
                </button>
                <button
                  type="button"
                  class="btn btn-link btn-sm p-0 text-decoration-none text-muted"
                  :disabled="loading"
                  @click="selectAll(false)"
                >
                  Solo una
                </button>
              </div>
            </div>

            <div
              v-if="availableMealTypes.length === 0"
              class="alert alert-warning py-2 px-3 small border mb-0"
            >
              Este sector ya tiene configurados los cupos para las
              {{ mealTypes.length || 4 }} comidas. Podés modificar los existentes desde la tabla
              principal.
            </div>

            <div v-else class="row g-2">
              <div v-for="m in availableMealTypes" :key="m.id" class="col-6">
                <div
                  class="card h-100 border transition-all"
                  :class="
                    selectedMealTypeIds.includes(m.id)
                      ? 'border-primary shadow-sm bg-body-tertiary'
                      : 'border-secondary-subtle'
                  "
                  style="cursor: pointer"
                  @click="toggleMeal(m.id)"
                >
                  <div
                    class="card-body py-2 px-3 d-flex align-items-center justify-content-between"
                  >
                    <label
                      :for="`quota-meal-check-${m.id}`"
                      class="small fw-semibold mb-0"
                      style="cursor: pointer"
                      @click.stop
                    >
                      {{ m.name }}
                    </label>
                    <input
                      :id="`quota-meal-check-${m.id}`"
                      class="form-check-input mt-0"
                      type="checkbox"
                      :checked="selectedMealTypeIds.includes(m.id)"
                      :disabled="loading"
                      @click.stop="toggleMeal(m.id)"
                    />
                  </div>
                </div>
              </div>
            </div>
          </fieldset>

          <!-- Cantidad de comensales -->
          <div class="mb-2">
            <label for="quotaAmountInput" class="form-label small fw-semibold text-secondary">
              CANTIDAD DE COMENSALES (CUPO REGULAR)
            </label>
            <input
              id="quotaAmountInput"
              v-model="amount"
              type="number"
              min="1"
              max="999"
              step="1"
              class="form-control"
              :class="{ 'is-invalid': Boolean(amountError) }"
              placeholder="Ej: 15"
              :disabled="loading || (!isEditing && availableMealTypes.length === 0)"
              aria-describedby="quotaAmountFeedback quotaAmountHelp"
              required
            />
            <div v-if="amountError" id="quotaAmountFeedback" class="invalid-feedback d-block">
              {{ amountError }}
            </div>
            <div id="quotaAmountHelp" class="form-text small text-muted">
              Límite para solicitudes regulares. Los excedentes quedan como excepción.
            </div>
          </div>
        </div>

        <!-- Footer -->
        <div class="modal-footer border-top py-3 px-4">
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
            :disabled="
              !sectorId ||
              Boolean(amountError) ||
              loading ||
              (!isEditing && (availableMealTypes.length === 0 || selectedMealTypeIds.length === 0))
            "
            @click="handleConfirm"
          >
            <span
              v-if="loading"
              class="spinner-border spinner-border-sm me-1"
              role="status"
              aria-hidden="true"
            ></span>
            {{
              isEditing ? 'Guardar Cambios' : `Asignar a (${selectedMealTypeIds.length}) Comida(s)`
            }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
