<!-- Modal para buscar e incorporar médicos Residentes al pedido -->
<script setup>
import { ref, watch, nextTick } from 'vue';
import { searchPersonnel } from '../../services/personnel.js';

const props = defineProps({
  show: {
    type: Boolean,
    default: false,
  },
  residenteTypeId: {
    type: Number,
    default: null,
  },
  existingPersonIds: {
    type: Array,
    default: () => [],
  },
});

const emit = defineEmits(['close', 'add-resident']);

const modalRef = ref(null);
const query = ref('');
const loading = ref(false);
const results = ref([]);
const errorMessage = ref('');

async function focusModal() {
  await nextTick();
  modalRef.value?.focus();
}

watch(
  () => props.show,
  (isOpen) => {
    if (isOpen) focusModal();
  },
);

async function performSearch() {
  if (!query.value.trim()) {
    results.value = [];
    return;
  }
  loading.value = true;
  errorMessage.value = '';
  try {
    const res = await searchPersonnel({
      query: query.value,
      personnelTypeId: props.residenteTypeId,
    });
    results.value = Array.isArray(res.data) ? res.data : [];
  } catch {
    errorMessage.value = 'No se pudo buscar personal. Intentá de nuevo.';
  } finally {
    loading.value = false;
  }
}

function handleAdd(person) {
  emit('add-resident', person);
}

function handleClose() {
  query.value = '';
  results.value = [];
  errorMessage.value = '';
  emit('close');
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
    aria-labelledby="residentSearchModalTitle"
    @keydown.esc="handleClose"
  >
    <div class="modal-dialog modal-dialog-centered modal-lg">
      <div class="modal-content shadow">
        <div class="modal-header">
          <h5 id="residentSearchModalTitle" class="modal-title">Buscar e incorporar Residente</h5>
          <button
            type="button"
            class="btn-close"
            aria-label="Cerrar"
            @click="handleClose"
          ></button>
        </div>

        <div class="modal-body">
          <div class="mb-3">
            <label for="resident-search-query" class="form-label fw-semibold">
              Nombre, apellido o DNI del residente:
            </label>
            <div class="input-group">
              <input
                id="resident-search-query"
                v-model="query"
                type="search"
                class="form-control"
                placeholder="Ej: 38123456 o Gómez"
                autocomplete="off"
                @keyup.enter="performSearch"
              />
              <button
                class="btn btn-primary"
                type="button"
                :disabled="loading"
                @click="performSearch"
              >
                {{ loading ? 'Buscando...' : 'Buscar' }}
              </button>
            </div>
          </div>

          <div v-if="errorMessage" class="alert alert-danger py-2 small">
            {{ errorMessage }}
          </div>

          <div v-if="results.length > 0" class="table-responsive border rounded">
            <table class="table table-hover align-middle mb-0">
              <thead class="small">
                <tr>
                  <th>Apellido y Nombre</th>
                  <th>DNI</th>
                  <th>Tipo Menú</th>
                  <th></th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="p in results" :key="p.id">
                  <td>{{ p.last_name }}, {{ p.first_name }}</td>
                  <td>{{ p.dni }}</td>
                  <td>
                    <span class="badge badge-meal">
                      {{ p.menu_type?.name || 'General' }}
                    </span>
                  </td>
                  <td class="text-end">
                    <button
                      v-if="existingPersonIds.includes(p.id)"
                      class="btn btn-sm btn-outline-secondary"
                      disabled
                    >
                      Ya incorporado
                    </button>
                    <button v-else class="btn btn-sm btn-primary" @click="handleAdd(p)">
                      + Incorporar al pedido
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else-if="!loading && query.trim() !== ''" class="text-muted text-center py-4">
            No se encontraron residentes activos con ese criterio.
          </div>
        </div>

        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" @click="handleClose">Cerrar</button>
        </div>
      </div>
    </div>
  </div>
</template>
