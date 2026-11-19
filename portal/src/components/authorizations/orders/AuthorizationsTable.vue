<script setup>
import { getTodayApiDate, toDisplayDate } from '../../../utils/dates.js';
import AppIcon from '../../ui/AppIcon.vue';

defineProps({
  orders: {
    type: Array,
    required: true,
  },
});

const emit = defineEmits(['inspect', 'reject']);

function isPastOrder(order) {
  return Boolean(order?.load_date && order.load_date < getTodayApiDate());
}

function canRejectOrder(order) {
  if (!order || isPastOrder(order)) return false;
  return order.status === 'Confirmado' || order.status === 'En Revisión';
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
        <thead class="border-bottom">
          <tr class="small text-secondary text-uppercase" style="letter-spacing: 0.5px">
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
            <td class="fw-medium">{{ toDisplayDate(order.load_date) }}</td>
            <td>
              <span class="fw-bold">{{ order.sector_name || 'Sector Desconocido' }}</span>
            </td>

            <!-- Pedidas -->
            <td class="text-center">
              <span class="badge badge-neutral px-2 py-1 fs-6">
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
                    ? 'badge-status-authorized'
                    : 'badge-neutral text-muted'
                "
              >
                {{ order.total_authorized }}
              </span>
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
                    class="badge badge-meal"
                  >
                    {{ meal }}: {{ count }}
                  </span>
                  <span
                    v-for="(count, menu) in order.requested_by_menu"
                    :key="`req-menu-${menu}`"
                    class="badge badge-neutral"
                  >
                    Menú {{ menu }}: {{ count }}
                  </span>
                </div>

                <!-- Autorizadas por comida y menú -->
                <div
                  v-if="hasKeys(order.authorized_by_meal) || hasKeys(order.authorized_by_menu)"
                  class="small d-flex gap-1 flex-wrap align-items-center"
                >
                  <span class="text-secondary fw-semibold me-1" style="font-size: 0.7rem">
                    Autoriz.:
                  </span>
                  <span
                    v-for="(count, meal) in order.authorized_by_meal"
                    :key="`auth-meal-${meal}`"
                    class="badge badge-status-authorized"
                  >
                    {{ meal }}: {{ count }}
                  </span>
                  <span
                    v-for="(count, menu) in order.authorized_by_menu"
                    :key="`auth-menu-${menu}`"
                    class="badge badge-neutral"
                  >
                    Menú {{ menu }}: {{ count }}
                  </span>
                </div>
              </div>
            </td>

            <!-- Estado -->
            <td>
              <span v-if="order.status === 'Autorizado'" class="badge badge-status-authorized">
                Autorizado
              </span>
              <div v-else-if="order.status === 'Rechazado'">
                <span class="badge badge-status-rejected" :title="order.rejection_reason">
                  Rechazado
                </span>
                <div
                  v-if="order.rejection_reason"
                  class="small text-danger mt-1 text-truncate"
                  style="max-width: 180px"
                  :title="order.rejection_reason"
                >
                  {{ order.rejection_reason }}
                </div>
              </div>
              <span v-else-if="order.status === 'Confirmado'" class="badge badge-status-pending">
                Confirmado
              </span>
              <span v-else class="badge badge-status-review"> {{ order.status }} </span>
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
                  <AppIcon name="pencil" :size="13" />
                  <span>{{ getActionLabel(order) }}</span>
                </button>

                <!-- Botón Rechazar (solo si está Confirmado o En Revisión y no es de un día anterior) -->
                <button
                  v-if="canRejectOrder(order)"
                  v-tooltip="'Rechazar pedido'"
                  type="button"
                  class="btn btn-outline-danger"
                  aria-label="Rechazar pedido"
                  @click="emit('reject', order.id)"
                >
                  <AppIcon name="trash" :size="13" />
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
