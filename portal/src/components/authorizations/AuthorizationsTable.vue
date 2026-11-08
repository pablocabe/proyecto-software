<script setup>
import { formatYMD, formatDMY } from '../../composables/useDatePeriod.js';

defineProps({
  orders: {
    type: Array,
    required: true,
  },
});

const emit = defineEmits(['inspect', 'reject']);

const todayStr = formatYMD(new Date());

function isPastOrder(order) {
  return Boolean(order?.load_date && order.load_date < todayStr);
}

function canRejectOrder(order) {
  if (!order || isPastOrder(order)) return false;
  return order.status === 'Pendiente';
}

function getActionLabel(order) {
  if (isPastOrder(order) || order?.status === 'Rechazado') {
    return 'Ver';
  }
  return order?.status === 'Autorizado' ? 'Corregir' : 'Revisar';
}

function hasKeys(obj) {
  return Boolean(obj && typeof obj === 'object' && Object.keys(obj).length > 0);
}
</script>

<template>
  <div class="card border-0 shadow-sm mb-4">
    <div class="table-responsive">
      <table class="table table-hover align-middle mb-0">
        <thead class="table-light border-bottom">
          <tr class="small text-secondary text-uppercase" style="letter-spacing: 0.5px">
            <th scope="col" style="width: 80px">ID</th>
            <th scope="col">Fecha</th>
            <th scope="col">Sector</th>
            <th scope="col" class="text-center">Solicitadas</th>
            <th scope="col" class="text-center">Autorizadas</th>
            <th scope="col">Distribución (Comida y Menú)</th>
            <th scope="col">Estado</th>
            <th scope="col" class="text-end" style="width: 170px">Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="order in orders" :key="order.id">
            <td class="fw-semibold font-monospace small text-muted">#{{ order.id }}</td>
            <td class="fw-medium text-dark">{{ formatDMY(order.load_date) }}</td>
            <td>
              <span class="fw-bold text-dark">{{ order.sector_name || 'Sector Desconocido' }}</span>
            </td>

            <!-- Pedidas -->
            <td class="text-center">
              <span class="badge bg-light text-dark border px-2 py-1 fs-6">
                {{ order.total_requested }}
              </span>
              <div class="small text-muted mt-1">
                {{ order.regular_count }} reg · {{ order.exception_count }} exc
              </div>
            </td>

            <!-- Autorizadas -->
            <td class="text-center">
              <span
                class="badge px-2 py-1 fs-6"
                :class="
                  order.total_authorized > 0
                    ? 'bg-success-subtle text-success border border-success-subtle'
                    : 'bg-light text-muted border'
                "
              >
                {{ order.total_authorized }}
              </span>
              <div
                v-if="
                  order.authorized_regular !== undefined || order.authorized_exception !== undefined
                "
                class="small text-muted mt-1"
              >
                {{ order.authorized_regular ?? 0 }} reg · {{ order.authorized_exception ?? 0 }} exc
              </div>
            </td>

            <!-- Desglose de comidas y menús (pedidas y autorizadas) -->
            <td>
              <div class="d-flex flex-column gap-1">
                <!-- Pedidas por comida y menú -->
                <div class="small d-flex gap-1 flex-wrap align-items-center">
                  <span class="text-muted fw-semibold me-1" style="font-size: 0.7rem">
                    Pedidas:
                  </span>
                  <span
                    v-for="(count, meal) in order.requested_by_meal"
                    :key="`req-meal-${meal}`"
                    class="badge bg-light text-secondary border"
                  >
                    {{ meal }}: {{ count }}
                  </span>
                  <span
                    v-for="(count, menu) in order.requested_by_menu"
                    :key="`req-menu-${menu}`"
                    class="badge bg-white text-dark border"
                  >
                    Menú {{ menu }}: {{ count }}
                  </span>
                </div>

                <!-- Autorizadas por comida y menú -->
                <div
                  v-if="hasKeys(order.authorized_by_meal) || hasKeys(order.authorized_by_menu)"
                  class="small d-flex gap-1 flex-wrap align-items-center"
                >
                  <span class="text-success fw-semibold me-1" style="font-size: 0.7rem">
                    Autoriz.:
                  </span>
                  <span
                    v-for="(count, meal) in order.authorized_by_meal"
                    :key="`auth-meal-${meal}`"
                    class="badge bg-success-subtle text-success border border-success-subtle"
                  >
                    {{ meal }}: {{ count }}
                  </span>
                  <span
                    v-for="(count, menu) in order.authorized_by_menu"
                    :key="`auth-menu-${menu}`"
                    class="badge bg-success-subtle text-success-emphasis border border-success-subtle"
                  >
                    Menú {{ menu }}: {{ count }}
                  </span>
                </div>
              </div>
            </td>

            <!-- Estado -->
            <td>
              <span
                v-if="order.status === 'Autorizado'"
                class="badge bg-success-subtle text-success border border-success-subtle"
              >
                Autorizado
              </span>
              <span
                v-else-if="order.status === 'Rechazado'"
                class="badge bg-danger-subtle text-danger border border-danger-subtle"
                :title="order.rejection_reason"
              >
                Rechazado
              </span>
              <span
                v-else
                class="badge bg-warning-subtle text-warning-emphasis border border-warning-subtle"
              >
                Pendiente
              </span>
            </td>

            <!-- Acciones -->
            <td class="text-end">
              <div class="btn-group btn-group-sm">
                <!-- Botón Revisar / Corregir / Ver -->
                <button
                  type="button"
                  class="btn btn-outline-primary d-inline-flex align-items-center gap-1"
                  @click="emit('inspect', order.id)"
                >
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    width="13"
                    height="13"
                    fill="currentColor"
                    viewBox="0 0 16 16"
                  >
                    <path
                      d="M12.146.146a.5.5 0 0 1 .708 0l3 3a.5.5 0 0 1 0 .708l-10 10a.5.5 0 0 1-.168.11l-5 2a.5.5 0 0 1-.65-.65l2-5a.5.5 0 0 1 .11-.168l10-10zM11.207 2.5 13.5 4.793 14.793 3.5 12.5 1.207 11.207 2.5zm1.586 3L10.5 3.207 4 9.707V10h.5a.5.5 0 0 1 .5.5v.5h.5a.5.5 0 0 1 .5.5v.5h.293l6.5-6.5zm-9.761 5.175-.106.106-1.528 3.821 3.821-1.528.106-.106A.5.5 0 0 1 5 12.5V12h-.5a.5.5 0 0 1-.5-.5V11h-.5a.5.5 0 0 1-.468-.325z"
                    />
                  </svg>
                  <span>{{ getActionLabel(order) }}</span>
                </button>

                <!-- Botón Rechazar (solo si está Pendiente y no es de un día anterior) -->
                <button
                  v-if="canRejectOrder(order)"
                  v-tooltip="'Rechazar pedido'"
                  type="button"
                  class="btn btn-outline-danger"
                  aria-label="Rechazar pedido"
                  @click="emit('reject', order.id)"
                >
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    width="13"
                    height="13"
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
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
