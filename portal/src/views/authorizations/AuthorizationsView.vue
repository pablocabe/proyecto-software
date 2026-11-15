<script setup>
import { ref, onMounted } from 'vue';
import { useDatePeriod } from '../../composables/useDatePeriod.js';
import {
  listAuthorizations,
  getAuthorizationDates,
  getAuthorizationDetail,
  authorizeOrder,
  rejectOrder,
  generateResidentLunches,
  downloadAuthorizedMealsCsv,
  downloadAuthorizationsSummaryCsv,
} from '../../services/authorizations.js';
import { readPaginated } from '../../services/pagination.js';
import { listSectors } from '../../services/sectors.js';
import { useFeedbackStore } from '../../stores/feedback.js';
import { useConfigurationStore } from '../../stores/configuration.js';
import { messageForApiError } from '../../utils/httpErrors.js';

import LoadingBlock from '../../components/layout/LoadingBlock.vue';
import EmptyState from '../../components/layout/EmptyState.vue';
import AppPagination from '../../components/ui/AppPagination.vue';
import AuthorizationsFilters from '../../components/authorizations/AuthorizationsFilters.vue';
import AuthorizationsTable from '../../components/authorizations/AuthorizationsTable.vue';
import OrderDetailModal from '../../components/authorizations/OrderDetailModal.vue';
import RejectOrderModal from '../../components/authorizations/RejectOrderModal.vue';
import ResidentLunchesModal from '../../components/authorizations/ResidentLunchesModal.vue';

const feedback = useFeedbackStore();
const configStore = useConfigurationStore();

// Períodos y fechas con Composable
const {
  viewMode,
  startDate,
  endDate,
  periodLabel,
  setViewMode,
  navigatePeriod,
  goToToday,
  setSingleDate,
} = useDatePeriod('day');

// Filtros y estado del listado
const isLoading = ref(false);
const orders = ref([]);
const pagination = ref({
  page: 1,
  perPage: configStore.itemsPerPage,
  total: 0,
  totalPages: 1,
});
const sectors = ref([]);
const activeDates = ref([]);

const filters = ref({
  startDate,
  endDate,
  sectorId: '',
  mealTypeId: '',
  menuTypeId: '',
  condition: '',
  status: 'confirmado',
});

// Modales y acciones
const showDetailModal = ref(false);
const isDetailLoading = ref(false);
const isDetailSubmitting = ref(false);
const selectedOrderDetail = ref(null);
const detailErrorMessage = ref('');

const showRejectModal = ref(false);
const isRejectSubmitting = ref(false);
const rejectingOrderId = ref(null);
const rejectionReason = ref('');

const showResidentModal = ref(false);
const isResidentSubmitting = ref(false);
const isDownloadingCsv = ref(false);

// Cargar pedidos según filtros
async function loadOrders(page = 1) {
  if (startDate.value && endDate.value && startDate.value > endDate.value) return;
  isLoading.value = true;
  try {
    const perPage = configStore.itemsPerPage;
    const parsed = readPaginated(
      await listAuthorizations({
        ...filters.value,
        startDate: startDate.value,
        endDate: endDate.value,
        page,
        perPage,
      }),
    );

    orders.value = parsed.items;
    pagination.value = {
      page: parsed.page || page,
      perPage: parsed.perPage || perPage,
      total: parsed.total || 0,
      totalPages: parsed.totalPages || 1,
    };
  } catch (err) {
    feedback.error(messageForApiError(err, 'Error al cargar el listado de pedidos.'));
  } finally {
    isLoading.value = false;
  }
}

// Fechas con pedidos en el período
async function loadDates() {
  if (!startDate.value || !endDate.value || startDate.value > endDate.value) return;
  try {
    const res = await getAuthorizationDates({
      startDate: startDate.value,
      endDate: endDate.value,
      sectorId: filters.value.sectorId || undefined,
    });
    activeDates.value = res.data || [];
  } catch {
    activeDates.value = [];
  }
}

function handleFilterChange() {
  pagination.value.page = 1;
  loadOrders(1);
  loadDates();
}

function handleStartDateChange(newVal) {
  startDate.value = newVal;
  if (endDate.value && endDate.value < newVal) {
    endDate.value = newVal;
  }
  handleFilterChange();
}

function handleEndDateChange(newVal) {
  endDate.value = newVal;
  if (startDate.value && startDate.value > newVal) {
    startDate.value = newVal;
  }
  handleFilterChange();
}

function handleViewMode(mode) {
  setViewMode(mode);
  handleFilterChange();
}

function handleNavigate(step) {
  navigatePeriod(step);
  handleFilterChange();
}

function handleToday() {
  goToToday();
  handleFilterChange();
}

function handleQuickDate(dateStr) {
  setSingleDate(dateStr);
  handleFilterChange();
}

// Abrir detalle para autorizar
async function openOrderDetail(orderId) {
  showDetailModal.value = true;
  isDetailLoading.value = true;
  selectedOrderDetail.value = null;
  detailErrorMessage.value = '';

  try {
    const detail = await getAuthorizationDetail(orderId);
    detail.id = detail.order_id ?? detail.id ?? orderId;
    selectedOrderDetail.value = detail;
  } catch (err) {
    feedback.error(messageForApiError(err, 'No se pudo cargar el detalle del pedido.'));
    showDetailModal.value = false;
  } finally {
    isDetailLoading.value = false;
  }
}

// Guardar autorizaciones nominadas
async function handleConfirmAuthorizations(payload) {
  const targetId =
    payload.orderId || selectedOrderDetail.value?.order_id || selectedOrderDetail.value?.id;
  if (!targetId) {
    feedback.error('No se pudo identificar el ID del pedido a autorizar.');
    return;
  }

  isDetailSubmitting.value = true;
  detailErrorMessage.value = '';
  try {
    await authorizeOrder(targetId, payload);
    feedback.success(`Pedido #${targetId} actualizado exitosamente.`);
    showDetailModal.value = false;
    loadOrders(pagination.value.page);
    loadDates();
  } catch (err) {
    let errorText = messageForApiError(err, 'Error al autorizar el pedido.');
    if (err.status === 409) {
      errorText = `${errorText} Se recargará el detalle.`;
      openOrderDetail(targetId);
    }
    detailErrorMessage.value = errorText;
    feedback.error(errorText);
  } finally {
    isDetailSubmitting.value = false;
  }
}

// Rechazar pedido
function openRejectModal(orderId) {
  rejectingOrderId.value = orderId;
  rejectionReason.value = '';
  showRejectModal.value = true;
}

function openRejectFromDetail(orderId) {
  showDetailModal.value = false;
  openRejectModal(orderId);
}

async function handleConfirmReject(reason) {
  isRejectSubmitting.value = true;
  try {
    await rejectOrder(rejectingOrderId.value, reason);
    feedback.success(`Pedido #${rejectingOrderId.value} rechazado correctamente.`);
    showRejectModal.value = false;
    loadOrders(pagination.value.page);
    loadDates();
  } catch (err) {
    feedback.error(messageForApiError(err, 'Error al rechazar el pedido.'));
  } finally {
    isRejectSubmitting.value = false;
  }
}

// Almuerzos residentes
async function handleGenerateResidentLunches({
  startDate: sDate,
  endDate: eDate,
  excludedPersonIds = [],
}) {
  isResidentSubmitting.value = true;
  try {
    const res = await generateResidentLunches({
      startDate: sDate,
      endDate: eDate,
      excludedPersonIds,
    });
    feedback.success(res.message || 'Almuerzos de residentes generados y autorizados con éxito.');
    showResidentModal.value = false;
    loadOrders(pagination.value.page);
    loadDates();
  } catch (err) {
    feedback.error(messageForApiError(err, 'Error al generar almuerzos de residentes.'));
  } finally {
    isResidentSubmitting.value = false;
  }
}

// Exportación CSV
async function handleDownloadCsv() {
  isDownloadingCsv.value = true;
  try {
    await downloadAuthorizedMealsCsv({
      startDate: startDate.value,
      endDate: endDate.value,
      sectorId: filters.value.sectorId || undefined,
      mealTypeId: filters.value.mealTypeId || undefined,
      menuTypeId: filters.value.menuTypeId || undefined,
      condition: filters.value.condition || undefined,
      status: filters.value.status || undefined,
    });
    feedback.success('Detalle de comensales CSV descargado con éxito.');
  } catch (err) {
    feedback.error(messageForApiError(err, 'Error al descargar el archivo CSV.'));
  } finally {
    isDownloadingCsv.value = false;
  }
}

async function handleDownloadSummaryCsv() {
  isDownloadingCsv.value = true;
  try {
    await downloadAuthorizationsSummaryCsv({
      startDate: startDate.value,
      endDate: endDate.value,
      sectorId: filters.value.sectorId || undefined,
      mealTypeId: filters.value.mealTypeId || undefined,
      menuTypeId: filters.value.menuTypeId || undefined,
      condition: filters.value.condition || undefined,
      status: filters.value.status || undefined,
    });
    feedback.success('Resumen de totales CSV descargado con éxito.');
  } catch (err) {
    feedback.error(messageForApiError(err, 'Error al descargar el resumen CSV.'));
  } finally {
    isDownloadingCsv.value = false;
  }
}

onMounted(async () => {
  try {
    sectors.value = await listSectors();
  } catch {
    sectors.value = [];
  }
  loadOrders(1);
  loadDates();
});
</script>

<template>
  <div class="container-fluid py-4 px-md-4">
    <!-- Encabezado y Acciones Principales -->
    <div
      class="d-flex flex-column flex-md-row justify-content-between align-items-md-center gap-3 mb-4"
    >
      <div>
        <h2 class="h3 fw-bold mb-1">Autorización de Pedidos</h2>
        <p class="text-secondary small mb-0">
          Servicio de Alimentación · Revisión de viandas nominadas y cupos de comensales.
        </p>
      </div>

      <div class="d-flex gap-2 flex-wrap">
        <!-- Dropdown de Exportación CSV -->
        <div class="dropdown">
          <button
            class="btn btn-sm btn-outline-secondary dropdown-toggle d-inline-flex align-items-center gap-2"
            type="button"
            data-bs-toggle="dropdown"
            aria-expanded="false"
            :disabled="isDownloadingCsv"
          >
            <span
              v-if="isDownloadingCsv"
              class="spinner-border spinner-border-sm"
              role="status"
              aria-hidden="true"
            ></span>
            <svg
              xmlns="http://www.w3.org/2000/svg"
              width="14"
              height="14"
              fill="currentColor"
              viewBox="0 0 16 16"
            >
              <path
                d="M14 14V4.5L9.5 0H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2zM9.5 3A1.5 1.5 0 0 0 11 4.5h2V14a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V2a1 1 0 0 1 1-1h5.5v2z"
              />
              <path
                d="M5.5 10a.5.5 0 0 0 0 1h5a.5.5 0 0 0 0-1h-5zm0 2a.5.5 0 0 0 0 1h5a.5.5 0 0 0 0-1h-5z"
              />
            </svg>
            Exportar CSV
          </button>
          <ul class="dropdown-menu dropdown-menu-end shadow border-0">
            <li>
              <button class="dropdown-item py-2" type="button" @click="handleDownloadCsv">
                <div class="fw-semibold">Detalle de Comensales</div>
                <div class="small text-muted">Personas, DNI, comidas y menú</div>
              </button>
            </li>
            <li><hr class="dropdown-divider" /></li>
            <li>
              <button class="dropdown-item py-2" type="button" @click="handleDownloadSummaryCsv">
                <div class="fw-semibold">Resumen de Totales</div>
                <div class="small text-muted">Totales por sector, comida y menú</div>
              </button>
            </li>
          </ul>
        </div>

        <button
          type="button"
          class="btn btn-sm btn-primary d-inline-flex align-items-center gap-2"
          @click="showResidentModal = true"
        >
          <svg
            xmlns="http://www.w3.org/2000/svg"
            width="14"
            height="14"
            fill="currentColor"
            viewBox="0 0 16 16"
          >
            <path
              d="M7 14s-1 0-1-1 1-4 5-4 5 3 5 4-1 1-1 1H7Zm4-6a3 3 0 1 0 0-6 3 3 0 0 0 0 6Zm-5.784 6A2.238 2.238 0 0 1 5 13c0-1.355.68-2.75 1.936-3.72A6.325 6.325 0 0 0 5 9c-4 0-5 3-5 4s1 1 1 1h4.216ZM4.5 8a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z"
            />
          </svg>
          Almuerzos Residentes
        </button>
      </div>
    </div>

    <!-- Barra de Filtros y Navegación de Períodos -->
    <AuthorizationsFilters
      :start-date="startDate"
      :end-date="endDate"
      :sector-id="filters.sectorId"
      :meal-type-id="filters.mealTypeId"
      :menu-type-id="filters.menuTypeId"
      :condition="filters.condition"
      :status="filters.status"
      :view-mode="viewMode"
      :period-label="periodLabel"
      :sectors="sectors"
      :active-dates="activeDates"
      @update:start-date="handleStartDateChange"
      @update:end-date="handleEndDateChange"
      @update:sector-id="filters.sectorId = $event"
      @update:meal-type-id="filters.mealTypeId = $event"
      @update:menu-type-id="filters.menuTypeId = $event"
      @update:condition="filters.condition = $event"
      @update:status="filters.status = $event"
      @update:view-mode="handleViewMode"
      @navigate="handleNavigate"
      @today="handleToday"
      @change="handleFilterChange"
      @quick-date="handleQuickDate"
    />

    <!-- Estado: Loading, Empty o Tabla de Pedidos -->
    <LoadingBlock v-if="isLoading" text="Consultando pedidos y viandas..." />

    <EmptyState
      v-else-if="orders.length === 0"
      title="No se encontraron pedidos"
      description="No hay pedidos registrados con los filtros seleccionados."
    >
      <template #action>
        <button
          type="button"
          class="btn btn-sm btn-outline-primary mt-2"
          @click="
            goToToday();
            filters.sectorId = '';
            filters.mealTypeId = '';
            filters.menuTypeId = '';
            filters.condition = '';
            filters.status = 'confirmado';
            handleFilterChange();
          "
        >
          Restablecer Filtros
        </button>
      </template>
    </EmptyState>

    <div v-else>
      <AuthorizationsTable :orders="orders" @inspect="openOrderDetail" @reject="openRejectModal" />

      <AppPagination
        v-model:page="pagination.page"
        :total-pages="pagination.totalPages"
        :total-items="pagination.total"
        item-label="pedidos"
        @update:page="loadOrders"
      />
    </div>

    <!-- Modales -->
    <OrderDetailModal
      :show="showDetailModal"
      :order-detail="selectedOrderDetail"
      :loading="isDetailLoading"
      :submitting="isDetailSubmitting"
      :error-message="detailErrorMessage"
      @close="
        showDetailModal = false;
        detailErrorMessage = '';
      "
      @confirm="handleConfirmAuthorizations"
      @reject="openRejectFromDetail"
      @clear-error="detailErrorMessage = ''"
    />

    <RejectOrderModal
      v-model:reason="rejectionReason"
      :show="showRejectModal"
      :order-id="rejectingOrderId"
      :loading="isRejectSubmitting"
      @close="showRejectModal = false"
      @confirm="handleConfirmReject"
    />

    <ResidentLunchesModal
      :show="showResidentModal"
      :loading="isResidentSubmitting"
      @close="showResidentModal = false"
      @confirm="handleGenerateResidentLunches"
    />
  </div>
</template>
