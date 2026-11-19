<script setup>
import { ref, computed } from 'vue';

const props = defineProps({
  residents: {
    type: Array,
    default: () => [],
  },
  excludedIds: {
    type: Object,
    required: true,
  },
  includedCount: {
    type: Number,
    default: 0,
  },
  loading: {
    type: Boolean,
    default: false,
  },
  loadingResidents: {
    type: Boolean,
    default: false,
  },
  residentsError: {
    type: String,
    default: '',
  },
  residentsErrorRetryable: {
    type: Boolean,
    default: false,
  },
  residentToDelete: {
    type: Object,
    default: null,
  },
  deletingResident: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits([
  'create',
  'include-all',
  'exclude-all',
  'toggle',
  'edit',
  'prompt-delete',
  'confirm-delete',
  'cancel-delete',
  'retry',
]);

const searchQuery = ref('');

const filteredResidents = computed(() => {
  const q = searchQuery.value.trim().toLowerCase();
  if (!q) return props.residents;
  return props.residents.filter(
    (r) =>
      `${r.last_name || ''} ${r.first_name || ''}`.toLowerCase().includes(q) ||
      (r.dni || '').includes(q),
  );
});

function isIncluded(id) {
  return !props.excludedIds.has(id);
}
</script>

<template>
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
          :disabled="loading || loadingResidents"
          @click="emit('create')"
        >
          + Nuevo Residente
        </button>
        <div class="btn-group btn-group-sm">
          <button
            type="button"
            class="btn btn-outline-secondary btn-sm"
            :disabled="loading || excludedIds.size === 0"
            @click="emit('include-all')"
          >
            Incluir todos
          </button>
          <button
            type="button"
            class="btn btn-outline-secondary btn-sm"
            :disabled="loading || excludedIds.size === residents.length"
            @click="emit('exclude-all')"
          >
            Excluir todos
          </button>
        </div>
      </div>
    </div>

    <!-- Slot para formulario de alta / edición -->
    <slot name="form"></slot>

    <!-- Confirmación inline para dar de baja a un residente -->
    <div
      v-if="residentToDelete"
      class="alert alert-warning d-flex flex-wrap justify-content-between align-items-center gap-2 py-2 px-3 mb-2 small"
    >
      <div>
        ¿Confirmás dar de baja la ficha del residente
        <strong>{{ residentToDelete.last_name }}, {{ residentToDelete.first_name }}</strong>
        (DNI {{ residentToDelete.dni }})?
      </div>
      <div class="d-flex gap-2">
        <button
          type="button"
          class="btn btn-sm btn-outline-secondary py-0"
          :disabled="deletingResident"
          @click="emit('cancel-delete')"
        >
          Cancelar
        </button>
        <button
          type="button"
          class="btn btn-sm btn-danger py-0"
          :disabled="deletingResident"
          @click="emit('confirm-delete')"
        >
          <span v-if="deletingResident" class="spinner-border spinner-border-sm me-1"></span>
          Confirmar baja
        </button>
      </div>
    </div>

    <!-- Buscador rápido -->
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
        <span class="spinner-border spinner-border-sm me-2 text-primary" role="status"></span>
        Cargando residentes activos...
      </div>

      <div v-else-if="residentsError" class="text-center py-4 px-3 small" role="alert">
        <div class="text-danger fw-semibold mb-2">{{ residentsError }}</div>
        <button
          v-if="residentsErrorRetryable"
          type="button"
          class="btn btn-sm btn-outline-primary"
          :disabled="loading"
          @click="emit('retry')"
        >
          Reintentar
        </button>
      </div>

      <div v-else-if="residents.length === 0" class="text-center py-4 text-muted small">
        No se encontraron residentes activos registrados en el sistema.
      </div>

      <div v-else-if="filteredResidents.length === 0" class="text-center py-4 text-muted small">
        No hay residentes que coincidan con la búsqueda.
      </div>

      <ul v-else class="list-group list-group-flush">
        <li
          v-for="r in filteredResidents"
          :key="r.id"
          class="list-group-item list-group-item-action d-flex align-items-center justify-content-between py-2 px-3"
          style="cursor: pointer"
          @click="emit('toggle', r.id)"
        >
          <div class="d-flex align-items-center gap-2">
            <input
              :id="`resident-check-${r.id}`"
              type="checkbox"
              class="form-check-input mt-0"
              :checked="isIncluded(r.id)"
              @click.stop="emit('toggle', r.id)"
            />
            <label :for="`resident-check-${r.id}`" class="mb-0" style="cursor: pointer" @click.stop>
              <span
                class="d-block small fw-semibold"
                :class="{ 'text-muted text-decoration-line-through': !isIncluded(r.id) }"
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
            <span v-else class="badge badge-status-pending small" style="font-size: 0.72rem">
              Excluido
            </span>

            <div class="btn-group btn-group-sm ms-1" @click.stop>
              <button
                type="button"
                class="btn btn-outline-primary btn-sm py-0 px-2"
                title="Editar ficha del residente"
                aria-label="Editar ficha del residente"
                :disabled="loading || deletingResident"
                @click.stop="emit('edit', r)"
              >
                Editar
              </button>
              <button
                type="button"
                class="btn btn-outline-danger btn-sm py-0 px-2"
                title="Dar de baja al residente"
                aria-label="Dar de baja al residente"
                :disabled="loading || deletingResident"
                @click.stop="emit('prompt-delete', r)"
              >
                &times;
              </button>
            </div>
          </div>
        </li>
      </ul>
    </div>

    <div class="form-text small text-muted mt-2">
      Podés dar de alta o editar fichas de residentes, o desmarcar a quienes se encuentren de
      licencia o no deban recibir almuerzo en este período.
    </div>
  </div>
</template>
