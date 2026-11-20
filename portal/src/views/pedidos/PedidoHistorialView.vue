<!-- Pantalla de Historial de Pedidos para el Jefe de Servicio -->
<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue';
import { useRouter } from 'vue-router';
import { useSessionStore } from '../../stores/session.js';
import { useConfigurationStore } from '../../stores/configuration.js';
import { useFeedbackStore } from '../../stores/feedback.js';
import { listOrders, deleteOrder } from '../../services/requests.js';
import { listMenuTypes } from '../../services/quotas.js';
import { readPaginated } from '../../services/pagination.js';
import { toDisplayDate, toDisplayDateTime, getDayName } from '../../utils/dates.js';
import { ORDER_STATUS_OPTIONS } from '../../utils/catalogs.js';
import { isOrderDateOpen } from '../../utils/cutoff.js';
import { isRetryableApiError, messageForApiError } from '../../utils/httpErrors.js';
import { resolveMealHours } from '../../utils/mealHours.js';

import PedidoStatusBadge from '../../components/pedidos/history/PedidoStatusBadge.vue';
import PedidoDetailModal from '../../components/pedidos/history/PedidoDetailModal.vue';
import ConfirmDialog from '../../components/ui/ConfirmDialog.vue';
import AppPagination from '../../components/ui/AppPagination.vue';
import EmptyState from '../../components/layout/EmptyState.vue';
import LoadingBlock from '../../components/layout/LoadingBlock.vue';

const router = useRouter();
const sessionStore = useSessionStore();
const configStore = useConfigurationStore();
const feedback = useFeedbackStore();

// Estado del listado
const loading = ref(true);
const loadError = ref('');
const orders = ref([]);
const pagination = ref({
  page: 1,
  perPage: configStore.itemsPerPage,
  total: 0,
  totalPages: 1,
});

// Filtros
const filterStatus = ref('');
const filterStartDate = ref('');
const filterEndDate = ref('');
const filterMealTypeId = ref('');
const filterMenuTypeId = ref('');

const hasActiveFilters = computed(() =>
  Boolean(
    filterStatus.value ||
    filterStartDate.value ||
    filterEndDate.value ||
    filterMealTypeId.value ||
    filterMenuTypeId.value,
  ),
);

// Catálogos para filtros
const menuTypes = ref([]);
const mealHours = computed(() => resolveMealHours(configStore.mealHours));

// Horario de corte (tick cada minuto para cruzar el cierre sin remount)
const now = ref(new Date());
let cutoffTickTimer = null;
const cutoffTime = computed(() => configStore.orderCutoff);

// Modal de detalle
const selectedOrderId = ref(null);
const showDetailModal = ref(false);

// Modal de cancelación / eliminación
const orderToDelete = ref(null);
const deleting = ref(false);
const showDeleteDialog = ref(false);

let ordersReqSeq = 0;

async function fetchOrders(page = 1) {
  const seq = ++ordersReqSeq;
  loading.value = true;
  loadError.value = '';
  try {
    const perPage = configStore.itemsPerPage;
    const params = {
      page,
      per_page: perPage,
    };
    if (filterStatus.value) params.status = filterStatus.value;
    if (filterStartDate.value) params.start_date = filterStartDate.value;
    if (filterEndDate.value) params.end_date = filterEndDate.value;
    if (filterMealTypeId.value) params.meal_type_id = filterMealTypeId.value;
    if (filterMenuTypeId.value) params.menu_type_id = filterMenuTypeId.value;

    const parsed = readPaginated(await listOrders(params));
    if (seq !== ordersReqSeq) return;

    if (parsed.items.length === 0 && page > 1) {
      const fallbackPage = Math.min(page - 1, Math.max(1, parsed.totalPages || 1));
      return await fetchOrders(fallbackPage);
    }

    orders.value = parsed.items;
    pagination.value = {
      page: parsed.page || page,
      perPage: parsed.perPage || perPage,
      total: parsed.total || 0,
      totalPages: parsed.totalPages || 1,
    };
  } catch (err) {
    if (seq !== ordersReqSeq) return;
    const msg = messageForApiError(err, 'No se pudieron cargar los pedidos.');
    if (isRetryableApiError(err)) {
      orders.value = [];
      loadError.value = msg;
    } else {
      feedback.error(msg);
    }
  } finally {
    if (seq === ordersReqSeq) {
      loading.value = false;
    }
  }
}

function handleApplyFilters() {
  pagination.value.page = 1;
  fetchOrders(1);
}

function handleResetFilters() {
  filterStatus.value = '';
  filterStartDate.value = '';
  filterEndDate.value = '';
  filterMealTypeId.value = '';
  filterMenuTypeId.value = '';
  pagination.value.page = 1;
  fetchOrders(1);
}

function canEdit(order) {
  if (order.status !== 'Confirmado' && order.status !== 'Rechazado') return false;
  return isOrderDateOpen(order.load_date, cutoffTime.value, now.value);
}

function canDelete(order) {
  if (order.status !== 'Confirmado') return false;
  return isOrderDateOpen(order.load_date, cutoffTime.value, now.value);
}

function getEditDisabledReason(order) {
  if (order.status !== 'Confirmado' && order.status !== 'Rechazado') {
    return 'Solo se pueden modificar pedidos en estado Confirmado o Rechazado.';
  }
  if (!isOrderDateOpen(order.load_date, cutoffTime.value, now.value)) {
    return `Superó el horario límite de modificación (${cutoffTime.value} hs del día anterior).`;
  }
  return '';
}

function getDeleteDisabledReason(order) {
  if (order.status !== 'Confirmado') {
    return 'Solo se pueden anular pedidos en estado Confirmado.';
  }
  if (!isOrderDateOpen(order.load_date, cutoffTime.value, now.value)) {
    return `Superó el horario límite de modificación (${cutoffTime.value} hs del día anterior).`;
  }
  return '';
}

function openDetail(orderId) {
  selectedOrderId.value = orderId;
  showDetailModal.value = true;
}

function handleEdit(order) {
  if (!canEdit(order)) return;
  router.push({ name: 'jefe-pedidos', query: { edit: order.id } });
}

function askDelete(order) {
  if (!canDelete(order)) return;
  orderToDelete.value = order;
  showDeleteDialog.value = true;
}

async function confirmDelete() {
  if (deleting.value || !orderToDelete.value) return;
  deleting.value = true;
  try {
    await deleteOrder(orderToDelete.value.id);
    feedback.success('Pedido cancelado y eliminado exitosamente.');
    showDeleteDialog.value = false;
    orderToDelete.value = null;
    fetchOrders(pagination.value.page);
  } catch (err) {
    feedback.error(messageForApiError(err, 'No se pudo eliminar el pedido.'));
  } finally {
    deleting.value = false;
  }
}

function formatMealsSummary(totalsByMeal) {
  if (!totalsByMeal || Object.keys(totalsByMeal).length === 0) return '';
  return Object.entries(totalsByMeal)
    .map(([meal, count]) => `${count} ${meal.toLowerCase()}`)
    .join(', ');
}

onMounted(async () => {
  cutoffTickTimer = setInterval(() => {
    now.value = new Date();
  }, 60_000);
  try {
    menuTypes.value = await listMenuTypes();
  } catch (err) {
    console.error('Error cargando tipos de menú:', err);
  }
  fetchOrders(1);
});

onUnmounted(() => {
  if (cutoffTickTimer) clearInterval(cutoffTickTimer);
});
</script>

<template>
  <div class="container-fluid py-3">
    <!-- Encabezado con título, sector y botón de nueva carga -->
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <div>
        <h1 class="h3 mb-0">Historial de Pedidos</h1>
        <div class="text-muted small">
          Sector:
          <span class="badge badge-role fs-6">
            {{ sessionStore.user?.sector?.name || 'Sin sector asignado' }}
          </span>
        </div>
      </div>
      <div>
        <router-link :to="{ name: 'jefe-pedidos' }" class="btn btn-primary px-3 py-2 fw-semibold">
          + Cargar Nuevo Pedido
        </router-link>
      </div>
    </div>

    <!-- Barra de Filtros -->
    <div class="card mb-3 shadow-sm border-0">
      <div class="card-body p-3">
        <form class="row g-2 align-items-end" @submit.prevent="handleApplyFilters">
          <div class="col-md-2 col-6">
            <label for="historial-estado" class="form-label small fw-semibold">Estado</label>
            <select id="historial-estado" v-model="filterStatus" class="form-select form-select-sm">
              <option value="">Todos los estados</option>
              <option v-for="opt in ORDER_STATUS_OPTIONS" :key="opt.value" :value="opt.value">
                {{ opt.label }}
              </option>
            </select>
          </div>
          <div class="col-md-2 col-6">
            <label for="historial-comida" class="form-label small fw-semibold">Comida</label>
            <select
              id="historial-comida"
              v-model="filterMealTypeId"
              class="form-select form-select-sm"
            >
              <option value="">Todas las comidas</option>
              <option v-for="m in mealHours" :key="m.id" :value="m.id">
                {{ m.name }}
              </option>
            </select>
          </div>
          <div class="col-md-2 col-6">
            <label for="historial-menu" class="form-label small fw-semibold">Tipo de menú</label>
            <select
              id="historial-menu"
              v-model="filterMenuTypeId"
              class="form-select form-select-sm"
            >
              <option value="">Todos los menús</option>
              <option v-for="menu in menuTypes" :key="menu.id" :value="menu.id">
                {{ menu.name }}
              </option>
            </select>
          </div>
          <div class="col-md-2 col-6">
            <label for="historial-desde" class="form-label small fw-semibold"
              >Desde (consumo)</label
            >
            <input
              id="historial-desde"
              v-model="filterStartDate"
              type="date"
              class="form-control form-control-sm"
            />
          </div>
          <div class="col-md-2 col-6">
            <label for="historial-hasta" class="form-label small fw-semibold"
              >Hasta (consumo)</label
            >
            <input
              id="historial-hasta"
              v-model="filterEndDate"
              type="date"
              class="form-control form-control-sm"
              :min="filterStartDate || undefined"
            />
          </div>
          <div class="col-md-2 col-12 d-flex gap-2" style="min-width: 0">
            <button
              type="submit"
              class="btn btn-outline-primary btn-sm flex-fill"
              style="min-width: 0"
            >
              Filtrar
            </button>
            <button
              type="button"
              class="btn btn-outline-secondary btn-sm flex-fill"
              style="min-width: 0"
              :disabled="loading || !hasActiveFilters"
              @click="handleResetFilters"
            >
              Limpiar
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- Contenido principal -->
    <LoadingBlock v-if="loading" text="Cargando historial de pedidos..." />

    <EmptyState
      v-else-if="loadError"
      title="No se pudieron cargar los pedidos"
      :description="loadError"
    >
      <template #action>
        <button
          type="button"
          class="btn btn-primary btn-sm mt-2"
          @click="fetchOrders(pagination.page)"
        >
          Reintentar
        </button>
      </template>
    </EmptyState>

    <div v-else>
      <EmptyState
        v-if="orders.length === 0"
        title="No se encontraron pedidos"
        description="No hay pedidos registrados con los filtros seleccionados."
      >
        <template #action>
          <router-link :to="{ name: 'jefe-pedidos' }" class="btn btn-primary btn-sm mt-2">
            Cargar un Pedido
          </router-link>
        </template>
      </EmptyState>

      <!-- Tabla de Pedidos -->
      <div v-else class="card shadow-sm border-0">
        <div class="table-responsive">
          <table class="table table-hover align-middle mb-0">
            <thead class="small">
              <tr>
                <th scope="col">Fecha de Consumo</th>
                <th scope="col">Estado</th>
                <th scope="col">Viandas</th>
                <th scope="col">Última Modificación</th>
                <th scope="col" class="text-end">Acciones</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="order in orders" :key="order.id">
                <td>
                  <div class="fw-semibold text-capitalize">
                    {{ getDayName(order.load_date) }}
                  </div>
                  <div class="small text-muted">
                    {{ toDisplayDate(order.load_date) }}
                  </div>
                </td>
                <td>
                  <PedidoStatusBadge :status="order.status" />
                </td>
                <td>
                  <span class="badge badge-neutral px-2 py-1 fs-7">
                    {{ order.total_requests }} vianda{{ order.total_requests === 1 ? '' : 's' }}
                  </span>
                  <div
                    v-if="formatMealsSummary(order.totals_by_meal)"
                    class="small text-muted mt-1"
                  >
                    {{ formatMealsSummary(order.totals_by_meal) }}
                  </div>
                </td>
                <td class="small text-muted">
                  {{ toDisplayDateTime(order.updated_at) || '&mdash;' }}
                </td>
                <td class="text-end">
                  <div class="btn-group btn-group-sm">
                    <!-- Ver Detalle -->
                    <button
                      type="button"
                      class="btn btn-outline-secondary"
                      title="Ver detalle del pedido"
                      @click="openDetail(order.id)"
                    >
                      Ver detalle
                    </button>

                    <!-- Editar -->
                    <button
                      type="button"
                      class="btn btn-outline-primary"
                      :disabled="!canEdit(order)"
                      :title="getEditDisabledReason(order) || 'Modificar comensales o viandas'"
                      @click="handleEdit(order)"
                    >
                      Editar
                    </button>

                    <!-- Cancelar / Eliminar -->
                    <button
                      type="button"
                      class="btn btn-outline-danger"
                      :disabled="!canDelete(order)"
                      :title="getDeleteDisabledReason(order) || 'Cancelar y eliminar pedido'"
                      @click="askDelete(order)"
                    >
                      Cancelar
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <AppPagination
          v-model:page="pagination.page"
          :total-pages="pagination.totalPages"
          :total-items="pagination.total"
          item-label="pedidos"
          @update:page="fetchOrders"
        />
      </div>
    </div>

    <!-- Modal de detalle -->
    <PedidoDetailModal
      :show="showDetailModal"
      :order-id="selectedOrderId"
      @close="showDetailModal = false"
    />

    <!-- Diálogo de confirmación para anular / eliminar -->
    <ConfirmDialog
      v-if="showDeleteDialog"
      title="Cancelar Pedido"
      :message="`¿Estás seguro de que deseás cancelar el pedido para la fecha ${toDisplayDate(orderToDelete?.load_date)}? Esta acción liberará los cupos y eliminará el registro.`"
      confirm-text="Sí, cancelar pedido"
      cancel-text="Volver"
      :pending="deleting"
      @confirm="confirmDelete"
      @cancel="showDeleteDialog = false"
    />
  </div>
</template>

<style scoped>
.fs-7 {
  font-size: 0.8rem;
}
</style>
