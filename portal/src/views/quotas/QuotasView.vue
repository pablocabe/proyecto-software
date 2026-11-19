<script setup>
import { computed, ref, onMounted } from 'vue';
import { listQuotas, createQuota, updateQuota, deleteQuota } from '../../services/quotas.js';
import { readPaginated } from '../../services/pagination.js';
import { listSectors } from '../../services/sectors.js';
import { useFeedbackStore } from '../../stores/feedback.js';
import { useConfigurationStore } from '../../stores/configuration.js';
import { isRetryableApiError, messageForApiError } from '../../utils/httpErrors.js';
import { resolveMealHours } from '../../utils/mealHours.js';
import LoadingBlock from '../../components/layout/LoadingBlock.vue';
import EmptyState from '../../components/layout/EmptyState.vue';
import AppPagination from '../../components/ui/AppPagination.vue';
import AppIcon from '../../components/ui/AppIcon.vue';
import ConfirmDialog from '../../components/ui/ConfirmDialog.vue';
import QuotasTable from '../../components/quotas/QuotasTable.vue';
import QuotaFormModal from '../../components/quotas/QuotaFormModal.vue';

const feedback = useFeedbackStore();
const configStore = useConfigurationStore();

const isLoading = ref(false);
const loadError = ref('');
const quotas = ref([]);
const allSectors = ref([]);
const sectors = computed(() => allSectors.value.filter((s) => s.is_active !== false));
const sectorNames = computed(() =>
  Object.fromEntries(allSectors.value.map((sec) => [sec.id, sec.name])),
);
const selectedSectorId = ref('');
const selectedMealTypeId = ref('');

// Paginación
const page = ref(1);
const totalPages = ref(1);
const totalRecords = ref(0);

// Misma fuente que pedidos/kiosco: meal_hours de GET /api/configuration.
const mealHours = computed(() => resolveMealHours(configStore.mealHours));
const mealNames = computed(() =>
  Object.fromEntries(mealHours.value.map((meal) => [meal.id, meal.name])),
);

// Modal de Creación / Edición
const showModal = ref(false);
const modalLoading = ref(false);
const editingQuota = ref(null);
const modalErrorMessage = ref('');

// Diálogo de confirmación para eliminar (ConfirmDialog)
const showDeleteDialog = ref(false);
const quotaToDelete = ref(null);
const deletePending = ref(false);

const isFiltered = computed(() => Boolean(selectedSectorId.value || selectedMealTypeId.value));

const deleteConfirmMessage = computed(() => {
  if (!quotaToDelete.value) return '';
  const mealName = mealNames.value[quotaToDelete.value.meal_type_id] || 'esta comida';
  const sectorName =
    quotaToDelete.value.sector_name ||
    sectorNames.value[quotaToDelete.value.sector_id] ||
    'este sector';
  return `¿Está seguro de que desea eliminar el cupo de ${mealName} para ${sectorName}?`;
});

async function loadSectors() {
  try {
    allSectors.value = await listSectors({ status: 'todos' });
  } catch {
    allSectors.value = [];
  }
}

let quotasReqSeq = 0;

async function loadQuotas(targetPage = 1) {
  const seq = ++quotasReqSeq;
  isLoading.value = true;
  loadError.value = '';
  try {
    const parsed = readPaginated(
      await listQuotas({
        sectorId: selectedSectorId.value || undefined,
        mealTypeId: selectedMealTypeId.value || undefined,
        page: targetPage,
        perPage: configStore.itemsPerPage,
      }),
    );

    if (seq !== quotasReqSeq) return;

    if (parsed.items.length === 0 && targetPage > 1) {
      const fallbackPage = Math.min(targetPage - 1, Math.max(1, parsed.totalPages || 1));
      return await loadQuotas(fallbackPage);
    }

    quotas.value = parsed.items;
    page.value = parsed.page || targetPage;
    totalPages.value = parsed.totalPages || 1;
    totalRecords.value = parsed.total || 0;
  } catch (err) {
    if (seq !== quotasReqSeq) return;
    const msg = messageForApiError(err, 'Error al cargar los cupos.');
    if (isRetryableApiError(err)) {
      quotas.value = [];
      loadError.value = msg;
    } else {
      feedback.error(msg);
    }
  } finally {
    if (seq === quotasReqSeq) {
      isLoading.value = false;
    }
  }
}

function handleFilter() {
  page.value = 1;
  loadQuotas(1);
}

function openCreateModal() {
  editingQuota.value = null;
  modalErrorMessage.value = '';
  showModal.value = true;
}

function openEditModal(quota) {
  editingQuota.value = quota;
  modalErrorMessage.value = '';
  showModal.value = true;
}

async function handleSaveQuota(payload) {
  if (modalLoading.value) return;
  modalLoading.value = true;
  modalErrorMessage.value = '';
  let partialCreated = 0;
  try {
    if (payload.id) {
      await updateQuota(payload.id, payload);
      feedback.success('Cupo actualizado con éxito.');
    } else if (Array.isArray(payload.mealTypeIds)) {
      for (const mId of payload.mealTypeIds) {
        await createQuota({
          sectorId: payload.sectorId,
          mealTypeId: mId,
          amount: payload.amount,
        });
        partialCreated++;
      }
      if (partialCreated === 0) {
        throw new Error('No se pudo configurar ningún cupo.');
      }
      feedback.success(`Se configuraron los cupos para ${partialCreated} comida(s).`);
    } else {
      await createQuota(payload);
      feedback.success('Cupo creado exitosamente.');
    }
    showModal.value = false;
    loadQuotas(page.value);
  } catch (err) {
    const baseMsg = messageForApiError(err, 'Error al guardar el cupo.');
    const errorText =
      partialCreated > 0
        ? `Se crearon ${partialCreated} cupo(s), pero ocurrió un error en el resto: ${baseMsg}`
        : baseMsg;
    modalErrorMessage.value = errorText;
    feedback.error(errorText);
    if (partialCreated > 0 || err?.status === 409) {
      loadQuotas(page.value);
    }
  } finally {
    modalLoading.value = false;
  }
}

function promptDeleteQuota(quota) {
  quotaToDelete.value = quota;
  showDeleteDialog.value = true;
}

async function handleConfirmDelete() {
  if (deletePending.value || !quotaToDelete.value) return;
  deletePending.value = true;
  try {
    await deleteQuota(quotaToDelete.value.id);
    feedback.success('Cupo eliminado correctamente.');
    showDeleteDialog.value = false;
    quotaToDelete.value = null;
    loadQuotas(page.value);
  } catch (err) {
    feedback.error(messageForApiError(err, 'Error al eliminar el cupo.'));
  } finally {
    deletePending.value = false;
  }
}

onMounted(async () => {
  await loadSectors();
  loadQuotas(1);
});
</script>

<template>
  <div class="container-fluid py-4 px-md-4">
    <!-- Encabezado Senior UX -->
    <div
      class="d-flex flex-column flex-md-row justify-content-between align-items-md-center gap-3 mb-4"
    >
      <div>
        <h2 class="h3 fw-bold mb-1">Gestión de Cupos por Sector</h2>
        <p class="text-secondary small mb-0">
          Servicio de Alimentación · Límites regulares de comensales para desayuno, almuerzo,
          merienda y cena.
        </p>
      </div>

      <button
        type="button"
        class="btn btn-sm btn-primary d-inline-flex align-items-center gap-2"
        :disabled="mealHours.length === 0"
        @click="openCreateModal"
      >
        <AppIcon name="plus" :size="14" />
        Nuevo Cupo
      </button>
    </div>

    <div
      v-if="mealHours.length === 0"
      class="alert alert-warning d-flex align-items-center justify-content-between gap-2 mb-4"
      role="alert"
    >
      <span>
        No se encontraron tipos de comida configurados en el sistema. Verificá la configuración
        general antes de administrar cupos.
      </span>
    </div>

    <!-- Filtros de búsqueda limpios -->
    <div class="card border-0 shadow-sm mb-4">
      <div class="card-body p-3 p-md-4">
        <div class="row g-3 align-items-end">
          <div class="col-md-5">
            <label for="filterSector" class="form-label small fw-semibold text-secondary"
              >SECTOR</label
            >
            <select
              id="filterSector"
              v-model="selectedSectorId"
              class="form-select form-select-sm"
              @change="handleFilter"
            >
              <option value="">Todos los sectores</option>
              <option v-for="sec in sectors" :key="sec.id" :value="sec.id">
                {{ sec.name }}
              </option>
            </select>
          </div>

          <div class="col-md-4">
            <label for="filterMeal" class="form-label small fw-semibold text-secondary"
              >COMIDA</label
            >
            <select
              id="filterMeal"
              v-model="selectedMealTypeId"
              class="form-select form-select-sm"
              @change="handleFilter"
            >
              <option value="">Todas las comidas</option>
              <option v-for="meal in mealHours" :key="meal.id" :value="meal.id">
                {{ meal.name }}
              </option>
            </select>
          </div>

          <div class="col-md-3 d-flex gap-2">
            <button
              type="button"
              class="btn btn-sm btn-outline-secondary w-100"
              :disabled="!isFiltered"
              @click="
                selectedSectorId = '';
                selectedMealTypeId = '';
                handleFilter();
              "
            >
              Limpiar Filtros
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Loading o Contenido -->
    <LoadingBlock v-if="isLoading" text="Cargando cupos..." />

    <EmptyState
      v-else-if="loadError"
      title="No se pudieron cargar los cupos"
      :description="loadError"
    >
      <template #action>
        <button type="button" class="btn btn-sm btn-primary mt-2" @click="loadQuotas(page)">
          Reintentar
        </button>
      </template>
    </EmptyState>

    <EmptyState
      v-else-if="quotas.length === 0"
      :title="isFiltered ? 'No se encontraron cupos' : 'No hay cupos registrados'"
      :description="
        isFiltered
          ? 'No hay cupos que coincidan con los filtros aplicados. Intente ajustar o restablecer la búsqueda.'
          : 'Todavía no se han configurado límites de cupos por sector.'
      "
    >
      <template #action>
        <button
          v-if="isFiltered"
          type="button"
          class="btn btn-sm btn-outline-secondary mt-2"
          @click="
            selectedSectorId = '';
            selectedMealTypeId = '';
            handleFilter();
          "
        >
          Limpiar Filtros
        </button>
        <button v-else type="button" class="btn btn-sm btn-primary mt-2" @click="openCreateModal">
          Crear Primer Cupo
        </button>
      </template>
    </EmptyState>

    <div v-else>
      <QuotasTable
        :quotas="quotas"
        :meal-names="mealNames"
        :sector-names="sectorNames"
        @edit="openEditModal"
        @delete="promptDeleteQuota"
      />

      <!-- Paginación Reutilizable -->
      <AppPagination
        v-model:page="page"
        :total-pages="totalPages"
        :total-items="totalRecords"
        item-label="cupos"
        @update:page="loadQuotas"
      />
    </div>

    <!-- Modal Formulario -->
    <QuotaFormModal
      :show="showModal"
      :quota="editingQuota"
      :loading="modalLoading"
      :sectors="sectors"
      :meal-types="mealHours"
      :existing-quotas="quotas"
      :error-message="modalErrorMessage"
      @close="
        showModal = false;
        modalErrorMessage = '';
      "
      @confirm="handleSaveQuota"
      @clear-error="modalErrorMessage = ''"
    />

    <!-- Diálogo de confirmación para eliminar (ConfirmDialog) -->
    <ConfirmDialog
      v-if="showDeleteDialog"
      title="Eliminar Cupo"
      :message="deleteConfirmMessage"
      confirm-text="Eliminar"
      cancel-text="Cancelar"
      :pending="deletePending"
      @confirm="handleConfirmDelete"
      @cancel="
        showDeleteDialog = false;
        quotaToDelete = null;
      "
    />
  </div>
</template>
