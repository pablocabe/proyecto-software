<!-- Modal para ver el detalle completo de un pedido -->
<script setup>
import { ref, watch } from 'vue';
import { getOrder } from '../../services/requests.js';
import { toDisplayDate, getDayName } from '../../utils/dates.js';
import PedidoStatusBadge from './PedidoStatusBadge.vue';
import LoadingBlock from '../layout/LoadingBlock.vue';

const props = defineProps({
  show: {
    type: Boolean,
    default: false,
  },
  orderId: {
    type: Number,
    default: null,
  },
});

const emit = defineEmits(['close']);

const loading = ref(false);
const error = ref('');
const order = ref(null);

async function loadDetail(id) {
  if (!id) return;
  loading.value = true;
  error.value = '';
  order.value = null;
  try {
    const data = await getOrder(id);
    order.value = data;
  } catch (err) {
    error.value = err.message || 'No se pudo cargar el detalle del pedido.';
  } finally {
    loading.value = false;
  }
}

watch(
  () => props.orderId,
  (newId) => {
    if (props.show && newId) {
      loadDetail(newId);
    }
  },
  { immediate: true },
);

watch(
  () => props.show,
  (isShowing) => {
    if (isShowing && props.orderId) {
      loadDetail(props.orderId);
    }
  },
);

function close() {
  emit('close');
}
</script>

<template>
  <div v-if="show" class="modal-backdrop fade show"></div>
  <div
    v-if="show"
    class="modal fade show d-block"
    tabindex="-1"
    role="dialog"
    aria-modal="true"
    @click.self="close"
  >
    <div class="modal-dialog modal-lg modal-dialog-centered modal-dialog-scrollable">
      <div class="modal-content shadow border-0">
        <!-- Encabezado del modal -->
        <div class="modal-header border-bottom pb-2">
          <div>
            <h5 class="modal-title fw-bold mb-0">Detalle del Pedido #{{ orderId }}</h5>
            <div v-if="order" class="small text-muted text-capitalize">
              {{ getDayName(order.load_date) }} {{ toDisplayDate(order.load_date) }}
              <span v-if="order.sector_name"> &bull; Sector: {{ order.sector_name }}</span>
            </div>
          </div>
          <button type="button" class="btn-close" aria-label="Cerrar" @click="close"></button>
        </div>

        <!-- Cuerpo del modal -->
        <div class="modal-body p-3">
          <LoadingBlock v-if="loading" message="Cargando información del pedido..." />

          <div v-else-if="error" class="alert alert-danger mb-0">
            {{ error }}
          </div>

          <div v-else-if="order">
            <!-- Estado y Alerta de rechazo -->
            <div class="d-flex align-items-center justify-content-between mb-3 p-2 bg-light rounded">
              <span class="small fw-semibold text-muted">Estado del pedido:</span>
              <PedidoStatusBadge :status="order.status" />
            </div>

            <div v-if="order.rejection_reason" class="alert alert-danger mb-3">
              <strong class="d-block mb-1">Motivo de rechazo:</strong>
              <span>{{ order.rejection_reason }}</span>
            </div>

            <!-- Resumen numérico -->
            <div class="row g-2 mb-3">
              <div class="col-sm-4">
                <div class="card bg-light border-0 text-center p-2">
                  <div class="small text-muted">Total Viandas</div>
                  <div class="fs-4 fw-bold text-primary">{{ order.requests?.length || 0 }}</div>
                </div>
              </div>
              <div class="col-sm-4">
                <div class="card bg-success-subtle border-0 text-center p-2">
                  <div class="small text-success-emphasis">Regulares</div>
                  <div class="fs-4 fw-bold text-success">
                    {{ order.requests?.filter((r) => r.condition === 'Regular').length || 0 }}
                  </div>
                </div>
              </div>
              <div class="col-sm-4">
                <div class="card bg-warning-subtle border-0 text-center p-2">
                  <div class="small text-warning-emphasis">Excepciones</div>
                  <div class="fs-4 fw-bold text-warning-emphasis">
                    {{ order.requests?.filter((r) => r.condition !== 'Regular').length || 0 }}
                  </div>
                </div>
              </div>
            </div>

            <!-- Listado de personas y comidas -->
            <h6 class="fw-bold mb-2">Comensales y Viandas Solicitadas</h6>
            <div class="table-responsive border rounded">
              <table class="table table-hover align-middle mb-0 small">
                <thead class="table-light">
                  <tr>
                    <th>Persona</th>
                    <th>DNI</th>
                    <th>Menú</th>
                    <th>Comida</th>
                    <th class="text-center">Condición</th>
                    <th class="text-center">Autorización</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="r in order.requests || []" :key="r.id">
                    <td class="fw-medium">{{ r.personnel_name }}</td>
                    <td class="text-muted">{{ r.personnel_dni }}</td>
                    <td>
                      <span class="badge bg-light text-dark border">
                        {{ r.menu_type }}
                      </span>
                    </td>
                    <td>
                      <span class="badge bg-secondary-subtle text-secondary-emphasis">
                        {{ r.meal_type }}
                      </span>
                    </td>
                    <td class="text-center">
                      <span
                        v-if="r.condition === 'Regular'"
                        class="badge bg-success-subtle text-success border border-success-subtle"
                      >
                        Regular
                      </span>
                      <span
                        v-else
                        class="badge bg-warning-subtle text-warning-emphasis border border-warning-subtle"
                      >
                        Excepción
                      </span>
                    </td>
                    <td class="text-center">
                      <template v-if="r.authorization">
                        <span
                          v-if="r.authorization.status === 'Autorizada'"
                          class="badge bg-success"
                        >
                          Autorizada
                        </span>
                        <span
                          v-else-if="r.authorization.status === 'Rechazada'"
                          class="badge bg-danger"
                        >
                          Rechazada
                        </span>
                        <span v-else class="badge bg-warning text-dark">
                          Pendiente
                        </span>
                      </template>
                      <span v-else class="text-muted small">&mdash;</span>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <!-- Pie del modal -->
        <div class="modal-footer border-top pt-2">
          <button type="button" class="btn btn-secondary px-4" @click="close">
            Cerrar
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
