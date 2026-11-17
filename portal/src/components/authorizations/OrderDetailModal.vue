<script setup>
import { ref, computed, watch, nextTick } from 'vue';
import { getTodayApiDate, toDisplayDate } from '../../utils/dates.js';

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

const modalRef = ref(null);
const decisions = ref({});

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
              <svg
                xmlns="http://www.w3.org/2000/svg"
                width="16"
                height="16"
                fill="currentColor"
                viewBox="0 0 16 16"
              >
                <path
                  d="M14 1a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H2a1 1 0 0 1-1-1V2a1 1 0 0 1 1-1h12zM2 0a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V2a2 2 0 0 0-2-2H2z"
                />
                <path
                  d="M4 4.5a.5.5 0 0 1 .5-.5h7a.5.5 0 0 1 0 1h-7a.5.5 0 0 1-.5-.5zm0 3a.5.5 0 0 1 .5-.5h7a.5.5 0 0 1 0 1h-7a.5.5 0 0 1-.5-.5zm0 3a.5.5 0 0 1 .5-.5h7a.5.5 0 0 1 0 1h-7a.5.5 0 0 1-.5-.5z"
                />
              </svg>
            </span>
            <div>
              <div class="d-flex align-items-center gap-2 flex-wrap">
                <h5 id="detailModalTitle" class="modal-title fw-bold mb-0">
                  Revisión de Pedido #{{ orderId }}
                </h5>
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
                        <svg
                          xmlns="http://www.w3.org/2000/svg"
                          width="13"
                          height="13"
                          fill="currentColor"
                          viewBox="0 0 16 16"
                        >
                          <path
                            d="M12.736 3.97a.733.733 0 0 1 1.047 0c.286.289.29.756.01 1.05L7.88 12.01a.733.733 0 0 1-1.065.02L3.217 8.384a.757.757 0 0 1 0-1.06.733.733 0 0 1 1.047 0l3.052 3.093 5.4-6.425z"
                          />
                        </svg>
                        Autorizar Todas
                      </button>
                      <button
                        type="button"
                        class="btn btn-sm btn-outline-primary d-inline-flex align-items-center justify-content-center gap-1"
                        :disabled="submitting || isReadOnly"
                        @click="selectOnlyRegulars"
                      >
                        <svg
                          xmlns="http://www.w3.org/2000/svg"
                          width="13"
                          height="13"
                          fill="currentColor"
                          viewBox="0 0 16 16"
                        >
                          <path
                            d="M6 10.5a.5.5 0 0 1 .5-.5h3a.5.5 0 0 1 0 1h-3a.5.5 0 0 1-.5-.5zm-2-3a.5.5 0 0 1 .5-.5h7a.5.5 0 0 1 0 1h-7a.5.5 0 0 1-.5-.5zm-2-3a.5.5 0 0 1 .5-.5h11a.5.5 0 0 1 0 1h-11a.5.5 0 0 1-.5-.5z"
                          />
                        </svg>
                        Solo Regulares
                      </button>
                      <button
                        type="button"
                        class="btn btn-sm btn-outline-secondary d-inline-flex align-items-center justify-content-center gap-1"
                        :disabled="submitting || isReadOnly"
                        @click="selectAll(false)"
                      >
                        <svg
                          xmlns="http://www.w3.org/2000/svg"
                          width="13"
                          height="13"
                          fill="currentColor"
                          viewBox="0 0 16 16"
                        >
                          <path
                            d="M4.646 4.646a.5.5 0 0 1 .708 0L8 7.293l2.646-2.647a.5.5 0 0 1 .708.708L8.707 8l2.647 2.646a.5.5 0 0 1-.708.708L8 8.707l-2.646 2.647a.5.5 0 0 1-.708-.708L7.293 8 4.646 5.354a.5.5 0 0 1 0-.708z"
                          />
                        </svg>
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
                              class="badge bg-info-subtle text-info-emphasis border border-info-subtle px-2 py-1 ms-1"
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
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="14"
              height="14"
              fill="currentColor"
              viewBox="0 0 16 16"
            >
              <path d="M8 15A7 7 0 1 1 8 1a7 7 0 0 1 0 14zm0 1A8 8 0 1 0 8 0a8 8 0 0 0 0 16z" />
              <path
                d="M8 4a.5.5 0 0 1 .5.5v3h3a.5.5 0 0 1 0 1h-3v3a.5.5 0 0 1-1 0v-3h-3a.5.5 0 0 1 0-1h3v-3A.5.5 0 0 1 8 4z"
              />
            </svg>
            <span>Solo lectura: no se permiten modificaciones sobre este pedido.</span>
          </div>

          <button
            v-else-if="canReject"
            type="button"
            class="btn btn-outline-danger btn-sm d-inline-flex align-items-center gap-1"
            :disabled="submitting || loading"
            @click="emit('reject', orderId)"
          >
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="14"
              height="14"
              fill="currentColor"
              viewBox="0 0 16 16"
            >
              <path
                d="M5.5 5.5A.5.5 0 0 1 6 6v6a.5.5 0 0 1-1 0V6a.5.5 0 0 1 .5-.5zm2.5 0a.5.5 0 0 1 .5.5v6a.5.5 0 0 1-1 0V6a.5.5 0 0 1 .5-.5zm3 .5a.5.5 0 0 0-1 0v6a.5.5 0 0 0 1 0V6z"
              />
              <path
                fill-rule="evenodd"
                d="M14.5 3a1 1 0 0 1-1 1H13v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V4h-.5a1 1 0 0 1-1-1V2a1 1 0 0 1 1-1H6a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1h3.5a1 1 0 0 1 1 1v1zM4.118 4 4 4.059V13a1 1 0 0 0 1 1h6a1 1 0 0 0 1-1V4.059L11.882 4H4.118zM2.5 3V2h11v1h-11z"
              />
            </svg>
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
