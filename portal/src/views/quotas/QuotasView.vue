<script setup>
import { computed, ref, onMounted } from 'vue';
import { listQuotas, createQuota, updateQuota, deleteQuota } from '../../services/quotas.js';
import { readPaginated } from '../../services/pagination.js';
import { listSectors } from '../../services/sectors.js';
import { useFeedbackStore } from '../../stores/feedback.js';
import { useConfigurationStore } from '../../stores/configuration.js';
import { messageForApiError } from '../../utils/httpErrors.js';
import { resolveMealHours } from '../../utils/mealHours.js';
import LoadingBlock from '../../components/layout/LoadingBlock.vue';
import EmptyState from '../../components/layout/EmptyState.vue';
import AppPagination from '../../components/ui/AppPagination.vue';
import ConfirmDialog from '../../components/ui/ConfirmDialog.vue';
import QuotasTable from '../../components/quotas/QuotasTable.vue';
import QuotaFormModal from '../../components/quotas/QuotaFormModal.vue';

const feedback = useFeedbackStore();
const configStore = useConfigurationStore();

const isLoading = ref(false);
const quotas = ref([]);
const sectors = ref([]);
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

// Dialog de Confirmación para Eliminar (Bootstrap Modal)
const showDeleteDialog = ref(false);
const quotaToDelete = ref(null);
const deletePending = ref(false);

async function loadSectors() {
  try {
    sectors.value = await listSectors();
  } catch {
    sectors.value = [];
  }
}

async function loadQuotas(targetPage = 1) {
  isLoading.value = true;
  try {
    const parsed = readPaginated(
      await listQuotas({
        sectorId: selectedSectorId.value || undefined,
        mealTypeId: selectedMealTypeId.value || undefined,
        page: targetPage,
        perPage: configStore.itemsPerPage,
      }),
    );

    quotas.value = parsed.items;
    page.value = parsed.page || targetPage;
    totalPages.value = parsed.totalPages || 1;
    totalRecords.value = parsed.total || 0;
  } catch (err) {
    feedback.error(messageForApiError(err, 'Error al cargar los cupos.'));
  } finally {
    isLoading.value = false;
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
  modalLoading.value = true;
  modalErrorMessage.value = '';
  try {
    if (payload.id) {
      await updateQuota(payload.id, payload);
      feedback.success('Cupo actualizado con éxito.');
    } else if (Array.isArray(payload.mealTypeIds)) {
      let successCount = 0;
      for (const mId of payload.mealTypeIds) {
        try {
          await createQuota({
            sectorId: payload.sectorId,
            mealTypeId: mId,
            amount: payload.amount,
          });
          successCount++;
        } catch (err) {
          if (err?.status === 409) {
            let existing = quotas.value.find(
              (q) => q.sector_id === payload.sectorId && q.meal_type_id === mId,
            );
            if (!existing) {
              const res = await listQuotas({
                sectorId: payload.sectorId,
                mealTypeId: mId,
                perPage: configStore.itemsPerPage,
              });
              const items = Array.isArray(res) ? res : res?.data || [];
              existing = items.find(
                (q) => q.sector_id === payload.sectorId && q.meal_type_id === mId,
              );
            }
            if (existing) {
              await updateQuota(existing.id, {
                sectorId: payload.sectorId,
                mealTypeId: mId,
                amount: payload.amount,
              });
              successCount++;
            } else {
              throw err;
            }
          } else {
            throw err;
          }
        }
      }
      if (successCount === 0) {
        throw new Error('No se pudo configurar ningún cupo.');
      }
      feedback.success(`Se configuraron los cupos para ${successCount} comida(s).`);
    } else {
      await createQuota(payload);
      feedback.success('Cupo creado exitosamente.');
    }
    showModal.value = false;
    loadQuotas(page.value);
  } catch (err) {
    const errorText = messageForApiError(err, 'Error al guardar el cupo.');
    modalErrorMessage.value = errorText;
    feedback.error(errorText);
  } finally {
    modalLoading.value = false;
  }
}

function promptDeleteQuota(quota) {
  quotaToDelete.value = quota;
  showDeleteDialog.value = true;
}

async function handleConfirmDelete() {
  if (!quotaToDelete.value) return;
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
        @click="openCreateModal"
      >
        <svg
          xmlns="http://www.w3.org/2000/svg"
          width="14"
          height="14"
          fill="currentColor"
          viewBox="0 0 16 16"
        >
          <path
            d="M8 4a.5.5 0 0 1 .5.5v3h3a.5.5 0 0 1 0 1h-3v3a.5.5 0 0 1-1 0v-3h-3a.5.5 0 0 1 0-1h3v-3A.5.5 0 0 1 8 4z"
          />
        </svg>
        Nuevo Cupo
      </button>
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
      v-else-if="quotas.length === 0"
      title="No hay cupos registrados"
      description="No se encontraron cupos para los filtros seleccionados."
    >
      <template #action>
        <button type="button" class="btn btn-sm btn-primary mt-2" @click="openCreateModal">
          Crear Primer Cupo
        </button>
      </template>
    </EmptyState>

    <div v-else>
      <QuotasTable
        :quotas="quotas"
        :meal-names="mealNames"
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

    <!-- Diálogo de Confirmación para Eliminar (Bootstrap Modal) -->
    <ConfirmDialog
      v-if="showDeleteDialog"
      title="Eliminar Cupo"
      :message="`¿Está seguro que desea eliminar el cupo de ${mealNames[quotaToDelete?.meal_type_id] || ''} para ${sectors.find((s) => s.id === quotaToDelete?.sector_id)?.name || 'este sector'}?`"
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
