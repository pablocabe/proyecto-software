<script setup>
import { ref, computed, onMounted } from 'vue';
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
import { getMenuTypes } from '../../services/quotas.js';
import { listSectors } from '../../services/sectors.js';
import { useFeedbackStore } from '../../stores/feedback.js';
import { useConfigurationStore } from '../../stores/configuration.js';
import { toDisplayDate } from '../../utils/dates.js';
import { isRetryableApiError, messageForApiError } from '../../utils/httpErrors.js';
import { resolveMealHours } from '../../utils/mealHours.js';

import LoadingBlock from '../../components/layout/LoadingBlock.vue';
import EmptyState from '../../components/layout/EmptyState.vue';
import AppPagination from '../../components/ui/AppPagination.vue';
import ConfirmDialog from '../../components/ui/ConfirmDialog.vue';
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
  setRange,
} = useDatePeriod('day');

// Filtros y estado del listado
const isLoading = ref(false);
const loadError = ref('');
const orders = ref([]);
const pagination = ref({
  page: 1,
  perPage: configStore.itemsPerPage,
  total: 0,
  totalPages: 1,
});
const sectors = ref([]);
const menuTypes = ref([
  { id: 1, name: 'General' },
  { id: 2, name: 'Vegetariano' },
  { id: 3, name: 'Celiaco' },
]);
const mealTypes = computed(() => resolveMealHours(configStore.mealHours));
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

// Confirmación antes de autorizar
const showAuthConfirmDialog = ref(false);
const pendingAuthPayload = ref(null);
const authConfirmTitle = ref('Confirmar autorización');
const authConfirmMessage = ref('');
const authConfirmText = ref('Confirmar');

const showRejectModal = ref(false);
const isRejectSubmitting = ref(false);
const rejectingOrderId = ref(null);
const rejectionReason = ref('');
const rejectErrorMessage = ref('');
const rejectFieldError = ref('');

const showResidentModal = ref(false);
const isResidentSubmitting = ref(false);
const residentResult = ref(null);
const showResidentConfirmDialog = ref(false);
const pendingResidentPayload = ref(null);
const residentConfirmMessage = ref('');

const isDownloadingCsv = ref(false);

let ordersReqSeq = 0;
let datesReqSeq = 0;

// Cargar pedidos según filtros
async function loadOrders(page = 1) {
  if (!startDate.value || !endDate.value || startDate.value > endDate.value) return;
  const seq = ++ordersReqSeq;
  isLoading.value = true;
  loadError.value = '';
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

    if (seq !== ordersReqSeq) return;

    if (parsed.items.length === 0 && page > 1) {
      const fallbackPage = Math.min(page - 1, Math.max(1, parsed.totalPages || 1));
      return await loadOrders(fallbackPage);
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
    const msg = messageForApiError(err, 'Error al cargar el listado de pedidos.');
    if (isRetryableApiError(err)) {
      orders.value = [];
      loadError.value = msg;
    } else {
      feedback.error(msg);
    }
  } finally {
    if (seq === ordersReqSeq) {
      isLoading.value = false;
    }
  }
}

// Fechas con pedidos en el período
async function loadDates() {
  if (!startDate.value || !endDate.value || startDate.value > endDate.value) return;
  const seq = ++datesReqSeq;
  try {
    const res = await getAuthorizationDates({
      startDate: startDate.value,
      endDate: endDate.value,
      sectorId: filters.value.sectorId || undefined,
    });
    if (seq !== datesReqSeq) return;
    activeDates.value = res.data || [];
  } catch {
    if (seq !== datesReqSeq) return;
    activeDates.value = [];
  }
}

function handleFilterChange() {
  pagination.value.page = 1;
  loadOrders(1);
  loadDates();
}

function handleStartDateChange(newVal) {
  if (!newVal) return;
  const nextEnd = endDate.value && endDate.value < newVal ? newVal : endDate.value;
  setRange(newVal, nextEnd);
  handleFilterChange();
}

function handleEndDateChange(newVal) {
  if (!newVal) return;
  const nextStart = startDate.value && startDate.value > newVal ? newVal : startDate.value;
  setRange(nextStart, newVal);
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

// Solicitar confirmación antes de guardar autorizaciones nominadas
function promptConfirmAuthorizations(payload) {
  const targetId =
    payload.orderId || selectedOrderDetail.value?.order_id || selectedOrderDetail.value?.id;
  if (!targetId) {
    feedback.error('No se pudo identificar el ID del pedido a autorizar.');
    return;
  }

  const authCount =
    payload.authorizedCount ?? payload.authorizations.filter((item) => item.is_authorized).length;
  const totalCount = payload.totalRequests ?? payload.authorizations.length;
  const regCount = payload.regularAuthorized ?? 0;
  const excCount = payload.exceptionAuthorized ?? 0;
  const currentStatus = payload.orderStatus || selectedOrderDetail.value?.status;

  if (authCount === 0 && currentStatus !== 'Autorizado') {
    detailErrorMessage.value =
      'Para desestimar todas las viandas de un pedido pendiente debés rechazar el pedido indicando un motivo obligatorio.';
    openRejectFromDetail(targetId);
    feedback.warning(
      'Para rechazar la totalidad del pedido es obligatorio ingresar el motivo de rechazo.',
    );
    return;
  }

  pendingAuthPayload.value = { ...payload, orderId: targetId };

  if (authCount === 0 && currentStatus === 'Autorizado') {
    authConfirmTitle.value = 'Confirmar revocación total del pedido';
    authConfirmMessage.value = `Estás por guardar 0 viandas autorizadas en el Pedido #${targetId}. El pedido pasará a estado Rechazado de forma definitiva y no podrá volver a corregirse. ¿Deseás continuar?`;
    authConfirmText.value = 'Sí, dejar en 0 autorizadas';
  } else {
    authConfirmTitle.value = `Confirmar autorización del Pedido #${targetId}`;
    authConfirmMessage.value = `¿Confirmás autorizar ${authCount} de ${totalCount} viandas (${regCount} regulares y ${excCount} por excepción) para el Pedido #${targetId}?`;
    authConfirmText.value = 'Confirmar autorización';
  }

  showAuthConfirmDialog.value = true;
}

async function executeConfirmAuthorizations() {
  if (!pendingAuthPayload.value) return;
  const payload = pendingAuthPayload.value;
  const targetId = payload.orderId;

  isDetailSubmitting.value = true;
  detailErrorMessage.value = '';
  try {
    await authorizeOrder(targetId, payload);
    feedback.success(`Pedido #${targetId} actualizado exitosamente.`);
    showAuthConfirmDialog.value = false;
    pendingAuthPayload.value = null;
    showDetailModal.value = false;
    loadOrders(pagination.value.page);
    loadDates();
  } catch (err) {
    showAuthConfirmDialog.value = false;
    pendingAuthPayload.value = null;
    let errorText = messageForApiError(err, 'Error al autorizar el pedido.');
    if (err.status === 409) {
      errorText = `${errorText} Se recargará el detalle.`;
      openOrderDetail(targetId);
      loadOrders(pagination.value.page);
      loadDates();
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
  rejectErrorMessage.value = '';
  rejectFieldError.value = '';
  showRejectModal.value = true;
}

function openRejectFromDetail(orderId) {
  showDetailModal.value = false;
  openRejectModal(orderId);
}

async function handleConfirmReject(reason) {
  isRejectSubmitting.value = true;
  rejectErrorMessage.value = '';
  rejectFieldError.value = '';
  try {
    await rejectOrder(rejectingOrderId.value, reason);
    feedback.success(`Pedido #${rejectingOrderId.value} rechazado correctamente.`);
    showRejectModal.value = false;
    loadOrders(pagination.value.page);
    loadDates();
  } catch (err) {
    const reasonFieldMsg = Array.isArray(err?.fields?.reason)
      ? err.fields.reason[0]
      : err?.fields?.reason;
    if (reasonFieldMsg) {
      rejectFieldError.value = String(reasonFieldMsg);
    }
    const msg = messageForApiError(err, 'Error al rechazar el pedido.');
    rejectErrorMessage.value = msg;
    feedback.error(msg);
    if (err?.status === 409) {
      showRejectModal.value = false;
      loadOrders(pagination.value.page);
      loadDates();
    }
  } finally {
    isRejectSubmitting.value = false;
  }
}

// Almuerzos residentes
function openResidentLunchesModal() {
  residentResult.value = null;
  showResidentModal.value = true;
}

function promptGenerateResidentLunches(payload) {
  pendingResidentPayload.value = payload;
  const rangeText =
    payload.startDate === payload.endDate
      ? toDisplayDate(payload.startDate)
      : `${toDisplayDate(payload.startDate)} al ${toDisplayDate(payload.endDate)}`;
  residentConfirmMessage.value = `¿Confirmás generar los pedidos de almuerzo ya autorizados en el sector Residentes para ${payload.includedCount ?? 0} residente(s) en el período ${rangeText}?`;
  showResidentConfirmDialog.value = true;
}

async function executeGenerateResidentLunches() {
  if (!pendingResidentPayload.value) return;
  const { startDate: sDate, endDate: eDate, excludedPersonIds = [] } = pendingResidentPayload.value;

  isResidentSubmitting.value = true;
  try {
    const res = await generateResidentLunches({
      startDate: sDate,
      endDate: eDate,
      excludedPersonIds,
    });
    showResidentConfirmDialog.value = false;
    pendingResidentPayload.value = null;
    residentResult.value = res;
    const genCount = res.generated_count ?? 0;
    const omitCount = res.omitted_count ?? (res.omitted?.length || 0);
    if (omitCount > 0) {
      feedback.warning(
        `Se generaron ${genCount} almuerzo(s) y se omitieron ${omitCount}. Revisá el detalle en el modal.`,
      );
    } else {
      feedback.success(
        `Se generaron y autorizaron ${genCount} almuerzo(s) de residentes con éxito.`,
      );
    }
    loadOrders(pagination.value.page);
    loadDates();
  } catch (err) {
    showResidentConfirmDialog.value = false;
    pendingResidentPayload.value = null;
    feedback.error(messageForApiError(err, 'Error al generar almuerzos de residentes.'));
  } finally {
    isResidentSubmitting.value = false;
  }
}

// Exportación CSV
async function handleDownloadCsv() {
  isDownloadingCsv.value = true;
  try {
    const currentStatus = filters.value.status;
    const normalizedStatus = (currentStatus || '').toLowerCase().trim();
    const isNonAuthorizedFilter =
      normalizedStatus === 'confirmado' || normalizedStatus === 'rechazado';
    await downloadAuthorizedMealsCsv({
      startDate: startDate.value,
      endDate: endDate.value,
      sectorId: filters.value.sectorId || undefined,
      mealTypeId: filters.value.mealTypeId || undefined,
      menuTypeId: filters.value.menuTypeId || undefined,
      condition: filters.value.condition || undefined,
      status: isNonAuthorizedFilter ? undefined : currentStatus || undefined,
    });
    if (isNonAuthorizedFilter) {
      feedback.warning(
        'El estado filtrado no contiene viandas aprobadas; se exportaron todas las comidas autorizadas del período.',
      );
    } else {
      feedback.success('Detalle de comensales CSV descargado con éxito.');
    }
  } catch (err) {
    feedback.error(messageForApiError(err, 'Error al descargar el archivo CSV.'));
  } finally {
    isDownloadingCsv.value = false;
  }
}

async function handleDownloadSummaryCsv(agrupamiento = '') {
  isDownloadingCsv.value = true;
  try {
    const filenameMap = {
      sector: 'resumen-sectores-autorizaciones.csv',
      dia: 'resumen-diario-autorizaciones.csv',
    };
    await downloadAuthorizationsSummaryCsv({
      filename: filenameMap[agrupamiento] || 'resumen-totales-autorizaciones.csv',
      startDate: startDate.value,
      endDate: endDate.value,
      sectorId: filters.value.sectorId || undefined,
      mealTypeId: filters.value.mealTypeId || undefined,
      menuTypeId: filters.value.menuTypeId || undefined,
      condition: filters.value.condition || undefined,
      status: filters.value.status || undefined,
      agrupamiento: agrupamiento || undefined,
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
  try {
    const resMenus = await getMenuTypes();
    const list = Array.isArray(resMenus) ? resMenus : resMenus?.data || [];
    if (list.length > 0) {
      menuTypes.value = list;
    }
  } catch {
    // Mantiene los tipos de menú por defecto si falla la consulta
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
              <button
                class="dropdown-item py-2"
                type="button"
                :disabled="isDownloadingCsv"
                @click="handleDownloadCsv"
              >
                <div class="fw-semibold">Detalle de Comensales</div>
                <div class="small text-muted">Personas autorizadas, DNI, comidas y menú</div>
              </button>
            </li>
            <li><hr class="dropdown-divider" /></li>
            <li>
              <button
                class="dropdown-item py-2"
                type="button"
                :disabled="isDownloadingCsv"
                @click="handleDownloadSummaryCsv('')"
              >
                <div class="fw-semibold">Resumen por Comida y Menú</div>
                <div class="small text-muted">Totales desglosados por comida y tipo de menú</div>
              </button>
            </li>
            <li>
              <button
                class="dropdown-item py-2"
                type="button"
                :disabled="isDownloadingCsv"
                @click="handleDownloadSummaryCsv('sector')"
              >
                <div class="fw-semibold">Resumen por Sector</div>
                <div class="small text-muted">Totales consolidados por sector hospitalario</div>
              </button>
            </li>
            <li>
              <button
                class="dropdown-item py-2"
                type="button"
                :disabled="isDownloadingCsv"
                @click="handleDownloadSummaryCsv('dia')"
              >
                <div class="fw-semibold">Resumen por Día</div>
                <div class="small text-muted">Totales consolidados por fecha del período</div>
              </button>
            </li>
          </ul>
        </div>

        <button
          type="button"
          class="btn btn-sm btn-primary d-inline-flex align-items-center gap-2"
          @click="openResidentLunchesModal"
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
      :meal-types="mealTypes"
      :menu-types="menuTypes"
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
      v-else-if="loadError"
      title="No se pudieron cargar los pedidos"
      :description="loadError"
    >
      <template #action>
        <button
          type="button"
          class="btn btn-sm btn-primary mt-2"
          @click="loadOrders(pagination.page)"
        >
          Reintentar
        </button>
      </template>
    </EmptyState>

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
      @confirm="promptConfirmAuthorizations"
      @reject="openRejectFromDetail"
      @clear-error="detailErrorMessage = ''"
    />

    <RejectOrderModal
      v-model:reason="rejectionReason"
      :show="showRejectModal"
      :order-id="rejectingOrderId"
      :loading="isRejectSubmitting"
      :error-message="rejectErrorMessage"
      :field-error="rejectFieldError"
      @close="showRejectModal = false"
      @confirm="handleConfirmReject"
      @clear-error="
        rejectErrorMessage = '';
        rejectFieldError = '';
      "
    />

    <ResidentLunchesModal
      :show="showResidentModal"
      :loading="isResidentSubmitting"
      :result="residentResult"
      @close="
        showResidentModal = false;
        residentResult = null;
      "
      @reset-result="residentResult = null"
      @confirm="promptGenerateResidentLunches"
    />

    <ConfirmDialog
      v-if="showAuthConfirmDialog"
      :title="authConfirmTitle"
      :message="authConfirmMessage"
      :confirm-text="authConfirmText"
      cancel-text="Volver a revisar"
      :pending="isDetailSubmitting"
      @confirm="executeConfirmAuthorizations"
      @cancel="
        showAuthConfirmDialog = false;
        pendingAuthPayload = null;
      "
    />

    <ConfirmDialog
      v-if="showResidentConfirmDialog"
      title="Confirmar generación de almuerzos"
      :message="residentConfirmMessage"
      confirm-text="Sí, generar almuerzos"
      cancel-text="Cancelar"
      :pending="isResidentSubmitting"
      @confirm="executeGenerateResidentLunches"
      @cancel="
        showResidentConfirmDialog = false;
        pendingResidentPayload = null;
      "
    />
  </div>
</template>
