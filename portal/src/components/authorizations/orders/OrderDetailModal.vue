<script setup>
import { ref, computed, watch } from 'vue';
import { useModalFocus } from '../../../composables/useModalFocus.js';
import { getTodayApiDate, toDisplayDate } from '../../../utils/dates.js';
import AppIcon from '../../ui/AppIcon.vue';

const props = defineProps({
  show: {
    type: Boolean,
    default: false,
  },
  orderDetail: {
    type: Object,
    default: null,
  },
  loading: {
    type: Boolean,
    default: false,
  },
  submitting: {
    type: Boolean,
    default: false,
  },
  errorMessage: {
    type: String,
    default: '',
  },
});

const emit = defineEmits(['close', 'confirm', 'reject', 'clear-error']);

const { modalRef } = useModalFocus(() => props.show);
const decisions = ref({});

// Resuelve de forma infalible el ID del pedido
const orderId = computed(() => {
  if (!props.orderDetail) return null;
  return props.orderDetail.order_id ?? props.orderDetail.id ?? null;
});

// Determina si el pedido pertenece a un día anterior al actual (modo solo lectura según enunciado)
const isPastOrder = computed(() => {
  if (!props.orderDetail) return false;
  const loadDateStr = props.orderDetail.load_date;
  if (!loadDateStr) return false;
  const today = getTodayApiDate();
  return loadDateStr < today;
});

const hasDelivered = computed(() =>
  Boolean(props.orderDetail?.requests?.some((r) => r.authorization?.is_delivered)),
);

const isReadOnly = computed(
  () => isPastOrder.value || props.orderDetail?.status === 'Rechazado' || hasDelivered.value,
);

const canReject = computed(() => {
  if (!props.orderDetail || isPastOrder.value || hasDelivered.value) return false;
  return props.orderDetail.status !== 'Autorizado' && props.orderDetail.status !== 'Rechazado';
});

watch(
  () => props.orderDetail,
  (detail) => {
    if (!detail || !Array.isArray(detail.requests)) {
      decisions.value = {};
      return;
    }
    const map = {};
    for (const req of detail.requests) {
      const auth = req.authorization;
      if (auth && auth.status) {
        map[req.request_detail_id] = auth.status.toLowerCase() === 'autorizada';
      } else {
        map[req.request_detail_id] = false;
      }
    }
    decisions.value = map;
  },
  { immediate: true },
);

const totalRequests = computed(() => props.orderDetail?.requests?.length || 0);
const authorizedCount = computed(() => Object.values(decisions.value).filter(Boolean).length);

const regularAuthorized = computed(() => {
  if (!props.orderDetail?.requests) return 0;
  return props.orderDetail.requests.filter(
    (r) => decisions.value[r.request_detail_id] && r.condition === 'Regular',
  ).length;
});

const exceptionAuthorized = computed(() => {
  if (!props.orderDetail?.requests) return 0;
  return props.orderDetail.requests.filter(
    (r) => decisions.value[r.request_detail_id] && r.condition !== 'Regular',
  ).length;
});

const breakdownByMeal = computed(() => {
  const map = {};
  for (const r of props.orderDetail?.requests || []) {
    const key = r.meal_type || 'Comida';
    if (!map[key]) map[key] = { requested: 0, authorized: 0 };
    map[key].requested += 1;
    if (decisions.value[r.request_detail_id]) {
      map[key].authorized += 1;
    }
  }
  return map;
});

const breakdownByMenu = computed(() => {
  const map = {};
  for (const r of props.orderDetail?.requests || []) {
    const key = r.menu_type || 'General';
    if (!map[key]) map[key] = { requested: 0, authorized: 0 };
    map[key].requested += 1;
    if (decisions.value[r.request_detail_id]) {
      map[key].authorized += 1;
    }
  }
  return map;
});

function selectAll(state) {
  if (isReadOnly.value || props.submitting || !props.orderDetail?.requests) return;
  const updated = { ...decisions.value };
  for (const req of props.orderDetail.requests) {
    updated[req.request_detail_id] = state;
  }
  decisions.value = updated;
}

function selectOnlyRegulars() {
  if (isReadOnly.value || props.submitting || !props.orderDetail?.requests) return;
  const updated = { ...decisions.value };
  for (const req of props.orderDetail.requests) {
    updated[req.request_detail_id] = req.condition === 'Regular';
  }
  decisions.value = updated;
}

function toggleItem(id) {
  if (isReadOnly.value || props.submitting) return;
  decisions.value[id] = !decisions.value[id];
}

function handleClose() {
  if (props.submitting) return;
  emit('close');
}

function handleConfirm() {
  if (isReadOnly.value || props.submitting || !orderId.value) return;
  const list = Object.entries(decisions.value).map(([detailId, isAuth]) => ({
    request_detail_id: Number(detailId),
    is_authorized: Boolean(isAuth),
    status: isAuth ? 'Autorizada' : 'Rechazada',
  }));

  emit('confirm', {
    orderId: orderId.value,
    authorizations: list,
    updatedAt: props.orderDetail.updated_at,
    authorizedCount: authorizedCount.value,
    totalRequests: totalRequests.value,
    regularAuthorized: regularAuthorized.value,
    exceptionAuthorized: exceptionAuthorized.value,
    orderStatus: props.orderDetail.status,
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
    aria-labelledby="detailModalTitle"
    style="background-color: rgba(15, 23, 42, 0.55); backdrop-filter: blur(4px); z-index: 1055"
    @click.self="handleClose"
    @keydown.esc="handleClose"
  >
    <div
      class="modal-dialog modal-xl modal-dialog-centered modal-dialog-scrollable modal-fullscreen-md-down"
      role="document"
    >
      <div class="modal-content border-0 shadow">
        <!-- Header Sobrio y Neutral -->
        <div class="modal-header border-bottom py-3 px-4">
          <div class="d-flex align-items-center gap-3 flex-wrap">
            <span class="p-2 rounded-circle border d-inline-flex icon-accent">
              <AppIcon name="card-list" :size="16" />
            </span>
            <div>
              <div class="d-flex align-items-center gap-2 flex-wrap">
                <h5 id="detailModalTitle" class="modal-title fw-bold mb-0">Revisión de Pedido</h5>
                <span v-if="orderDetail?.sector_name" class="badge badge-role px-2 py-1">
                  {{ orderDetail.sector_name }}
                </span>
                <span
                  v-if="orderDetail?.load_date"
                  class="badge badge-neutral px-2 py-1 font-monospace"
                >
                  {{ toDisplayDate(orderDetail.load_date) }}
                </span>
                <span v-if="isReadOnly" class="badge badge-status-pending px-2 py-1">
                  Solo Lectura
                </span>
              </div>
            </div>
          </div>
          <button
            type="button"
            class="btn-close"
            aria-label="Cerrar"
            :disabled="submitting"
            @click="handleClose"
          ></button>
        </div>

        <!-- Body -->
        <div class="modal-body p-4">
          <!-- Alerta de Error en línea -->
          <div
            v-if="errorMessage"
            class="alert alert-danger alert-dismissible d-flex align-items-center gap-2 mb-3 shadow-sm fade show"
            role="alert"
          >
            <AppIcon name="exclamation-triangle" :size="18" class="flex-shrink-0" />
            <div class="flex-grow-1 small">{{ errorMessage }}</div>
            <button
              type="button"
              class="btn-close"
              aria-label="Cerrar alerta"
              @click="emit('clear-error')"
            ></button>
          </div>

          <!-- Spinner mientras carga el detalle -->
          <div v-if="loading" class="text-center py-5">
            <div class="spinner-border text-primary" role="status">
              <span class="visually-hidden">Cargando viandas nominadas...</span>
            </div>
            <p class="text-muted small mt-2">Cargando comensales nominados...</p>
          </div>

          <template v-else-if="orderDetail">
            <!-- Motivo de rechazo si el pedido fue rechazado -->
            <div
              v-if="orderDetail.rejection_reason"
              class="alert alert-danger d-flex align-items-start gap-2 mb-3 shadow-sm"
              role="alert"
            >
              <div class="small">
                <strong>Motivo del rechazo:</strong> {{ orderDetail.rejection_reason }}
              </div>
            </div>

            <!-- Aviso de viandas entregadas (modo solo lectura) -->
            <div
              v-if="hasDelivered"
              class="alert alert-info d-flex align-items-start gap-2 mb-3 shadow-sm"
              role="status"
            >
              <div class="small">
                <strong>Solo lectura:</strong> Una o más viandas de este pedido ya fueron entregadas
                en el comedor, por lo que no se pueden modificar ni rechazar.
              </div>
            </div>

            <!-- Panel Superior: Tarjetas de Métricas y Acciones Masivas -->
            <div class="card shadow-sm mb-4">
              <div class="card-body p-3 p-md-4">
                <div class="row g-3 align-items-center">
                  <!-- Métrica 1: A Autorizar -->
                  <div class="col-sm-6 col-lg-3">
                    <div class="p-3 rounded border">
                      <div
                        class="small text-secondary fw-semibold text-uppercase"
                        style="font-size: 0.75rem; letter-spacing: 0.5px"
                      >
                        Total a Autorizar
                      </div>
                      <div class="d-flex align-items-baseline gap-2 mt-1">
                        <span class="fs-4 fw-bold font-monospace">{{ authorizedCount }}</span>
                        <span class="small text-muted">de {{ totalRequests }} viandas</span>
                      </div>
                    </div>
                  </div>

                  <!-- Métrica 2: Regulares -->
                  <div class="col-sm-6 col-lg-3">
                    <div class="p-3 rounded border">
                      <div
                        class="small text-muted fw-semibold text-uppercase"
                        style="font-size: 0.75rem; letter-spacing: 0.5px"
                      >
                        Regulares
                      </div>
                      <div class="d-flex align-items-baseline gap-2 mt-1">
                        <span class="fs-4 fw-bold font-monospace">{{ regularAuthorized }}</span>
                        <span class="small text-muted">autorizadas</span>
                      </div>
                    </div>
                  </div>

                  <!-- Métrica 3: Excepciones -->
                  <div class="col-sm-6 col-lg-3">
                    <div class="p-3 rounded border">
                      <div
                        class="small text-muted fw-semibold text-uppercase"
                        style="font-size: 0.75rem; letter-spacing: 0.5px"
                      >
                        Excepciones
                      </div>
                      <div class="d-flex align-items-baseline gap-2 mt-1">
                        <span class="fs-4 fw-bold text-primary font-monospace">{{
                          exceptionAuthorized
                        }}</span>
                        <span class="small text-muted">autorizadas</span>
                      </div>
                    </div>
                  </div>

                  <!-- Acciones Rápidas Masivas -->
                  <div class="col-lg-3 text-lg-end">
                    <div
                      class="small text-secondary fw-semibold mb-2"
                      style="font-size: 0.75rem; letter-spacing: 0.5px"
                    >
                      ACCIONES MASIVAS
                    </div>
                    <div class="d-flex flex-column gap-1">
                      <button
                        type="button"
                        class="btn btn-sm btn-outline-primary d-inline-flex align-items-center justify-content-center gap-1"
                        :disabled="submitting || isReadOnly"
                        @click="selectAll(true)"
                      >
                        <AppIcon name="check-lg" :size="13" />
                        Autorizar Todas
                      </button>
                      <button
                        type="button"
                        class="btn btn-sm btn-outline-primary d-inline-flex align-items-center justify-content-center gap-1"
                        :disabled="submitting || isReadOnly"
                        @click="selectOnlyRegulars"
                      >
                        <AppIcon name="filter" :size="13" />
                        Solo Regulares
                      </button>
                      <button
                        type="button"
                        class="btn btn-sm btn-outline-secondary d-inline-flex align-items-center justify-content-center gap-1"
                        :disabled="submitting || isReadOnly"
                        @click="selectAll(false)"
                      >
                        <AppIcon name="x" :size="13" />
                        Desmarcar Todas
                      </button>
                    </div>
                  </div>
                </div>

                <!-- Desglose pedido vs a autorizar por comida y menú -->
                <div class="mt-3 pt-3 border-top d-flex flex-wrap gap-3 small">
                  <div class="d-flex flex-wrap align-items-center gap-1">
                    <span class="text-secondary fw-semibold me-1">Por comida (Aut / Ped):</span>
                    <span
                      v-for="(counts, meal) in breakdownByMeal"
                      :key="`bd-meal-${meal}`"
                      class="badge badge-meal"
                    >
                      {{ meal }}: {{ counts.authorized }} / {{ counts.requested }}
                    </span>
                  </div>
                  <div class="d-flex flex-wrap align-items-center gap-1">
                    <span class="text-secondary fw-semibold me-1">Por menú (Aut / Ped):</span>
                    <span
                      v-for="(counts, menu) in breakdownByMenu"
                      :key="`bd-menu-${menu}`"
                      class="badge badge-neutral border"
                    >
                      Menú {{ menu }}: {{ counts.authorized }} / {{ counts.requested }}
                    </span>
                  </div>
                </div>
              </div>
            </div>

            <!-- Tabla de Viandas Nominadas -->
            <div class="card border-0 shadow-sm overflow-hidden">
              <div class="table-responsive">
                <table class="table table-hover align-middle mb-0">
                  <thead class="border-bottom">
                    <tr
                      class="small text-secondary text-uppercase"
                      style="font-size: 0.75rem; letter-spacing: 0.5px"
                    >
                      <th scope="col" style="width: 45px" class="text-center">#</th>
                      <th scope="col">Personal / Residente</th>
                      <th scope="col">Comida</th>
                      <th scope="col">Menú Dietario</th>
                      <th scope="col">Condición</th>
                      <th scope="col" class="text-center" style="width: 160px">Autorización</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(req, idx) in orderDetail.requests" :key="req.request_detail_id">
                      <td class="text-center text-muted small">{{ idx + 1 }}</td>
                      <td>
                        <div class="fw-bold">
                          {{ req.personnel?.last_name || '' }},
                          {{ req.personnel?.first_name || '' }}
                        </div>
                        <div class="small text-muted font-monospace">
                          DNI: {{ req.personnel?.dni || 'Sin documento' }}
                        </div>
                      </td>
                      <td>
                        <span class="badge badge-meal">
                          {{ req.meal_type || 'Comida' }}
                        </span>
                      </td>
                      <td>
                        <span class="badge badge-neutral">
                          {{ req.menu_type || 'General' }}
                        </span>
                      </td>
                      <td>
                        <span
                          v-if="req.condition === 'Regular'"
                          class="badge badge-status-regular px-2 py-1"
                        >
                          Regular
                        </span>
                        <span v-else class="badge badge-status-exception px-2 py-1">
                          Excepción
                        </span>
                      </td>
                      <td class="text-center">
                        <div
                          class="form-check form-switch d-inline-flex align-items-center gap-2 m-0"
                        >
                          <input
                            :id="`switch-${req.request_detail_id}`"
                            class="form-check-input"
                            type="checkbox"
                            role="switch"
                            :checked="decisions[req.request_detail_id]"
                            :disabled="submitting || isReadOnly"
                            @change="toggleItem(req.request_detail_id)"
                          />
                          <label
                            class="form-check-label small m-0"
                            :for="`switch-${req.request_detail_id}`"
                          >
                            <span
                              v-if="decisions[req.request_detail_id]"
                              class="badge badge-status-authorized px-2 py-1"
                            >
                              Autorizada
                            </span>
                            <span v-else class="badge badge-status-pending px-2 py-1">
                              No autorizada
                            </span>
                            <span
                              v-if="req.authorization?.is_delivered"
                              class="badge badge-role border px-2 py-1 ms-1"
                            >
                              Entregada
                            </span>
                          </label>
                        </div>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </template>
        </div>

        <!-- Footer -->
        <div class="modal-footer border-top d-flex justify-content-between py-3 px-4">
          <div v-if="isReadOnly" class="text-muted small d-flex align-items-center gap-1">
            <AppIcon name="plus-circle" :size="14" />
            <span>Solo lectura: no se permiten modificaciones sobre este pedido.</span>
          </div>

          <button
            v-else-if="canReject"
            type="button"
            class="btn btn-outline-danger btn-sm d-inline-flex align-items-center gap-1"
            :disabled="submitting || loading"
            @click="emit('reject', orderId)"
          >
            <AppIcon name="trash" :size="14" />
            Rechazar Pedido Completo
          </button>
          <div v-else></div>

          <div class="d-flex gap-2">
            <button
              type="button"
              class="btn btn-outline-secondary btn-sm"
              :disabled="submitting"
              @click="handleClose"
            >
              {{ isReadOnly ? 'Cerrar' : 'Cancelar' }}
            </button>
            <button
              v-if="!isReadOnly"
              type="button"
              class="btn btn-primary btn-sm d-inline-flex align-items-center gap-2 px-3"
              :disabled="submitting || loading"
              @click="handleConfirm"
            >
              <span
                v-if="submitting"
                class="spinner-border spinner-border-sm"
                role="status"
                aria-hidden="true"
              ></span>
              Guardar Autorizaciones ({{ authorizedCount }})
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
