<!-- Pantalla principal de Carga de Pedidos para el Jefe de Servicio -->
<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue';
import { useRouter, useRoute } from 'vue-router';
import { useSessionStore } from '../../stores/session.js';
import { useConfigurationStore } from '../../stores/configuration.js';
import { useFeedbackStore } from '../../stores/feedback.js';
import { createOrders, updateOrder, getOrder } from '../../services/requests.js';
import {
  getSectorPersonnel,
  listPersonnelTypes,
  deletePersonnel,
} from '../../services/personnel.js';
import { getSectorQuotas, listMenuTypes } from '../../services/quotas.js';
import { fetchAllPages, unwrapDataArray } from '../../services/pagination.js';
import {
  toDisplayDate,
  addDays,
  getDatesInRange,
  getDayName,
  getMaxEndDateForPeriod,
  isPeriodRangeValid,
} from '../../utils/dates.js';
import { isOrderDateOpen, getFirstAvailableDate } from '../../utils/cutoff.js';
import { estimateQuotaConditions, estimateMenuCounts } from '../../utils/quotaEstimate.js';
import { isRetryableApiError, messageForApiError } from '../../utils/httpErrors.js';
import { resolveMealHours, isLunchMeal } from '../../utils/mealHours.js';
import { isResidentPerson } from '../../utils/personnelValidation.js';

import CutoffBanner from '../../components/pedidos/entry/CutoffBanner.vue';
import QuotaSummary from '../../components/pedidos/entry/QuotaSummary.vue';
import ResidentSearch from '../../components/pedidos/entry/ResidentSearch.vue';
import PersonMealGrid from '../../components/pedidos/entry/PersonMealGrid.vue';
import PersonnelFixedForm from '../../components/pedidos/entry/PersonnelFixedForm.vue';
import OrderPreviewByDay from '../../components/pedidos/entry/OrderPreviewByDay.vue';
import ConfirmDialog from '../../components/ui/ConfirmDialog.vue';
import LoadingBlock from '../../components/layout/LoadingBlock.vue';
import EmptyState from '../../components/layout/EmptyState.vue';

const router = useRouter();
const route = useRoute();

const editingOrderId = computed(() => (route.query.edit ? Number(route.query.edit) : null));
const isEditing = computed(() => !!editingOrderId.value);
const sessionStore = useSessionStore();
const configStore = useConfigurationStore();
const feedback = useFeedbackStore();

// Estado general
const loading = ref(true);
const loadError = ref('');
const submitting = ref(false);
const showResidentModal = ref(false);

// Datos maestros
const personnelList = ref([]);
const quotas = ref([]);
/** true solo si getSectorQuotas respondió OK (distingue “sin cupos” de “falló la carga”). */
const quotasLoaded = ref(false);
const residenteTypeId = ref(null);
const fijoTypeId = ref(null);
const menuTypes = ref([]);

// Modales de Personal Fijo
const showPersonnelModal = ref(false);
const personnelToEdit = ref(null);
const showDeleteConfirm = ref(false);
const personToDelete = ref(null);
const deletingPersonnel = ref(false);

// Errores de validación junto al campo
const fieldErrors = ref({ meals: '', period: '' });

// Formulario de fechas y periodicidad
const periodicity = ref('diaria'); // 'diaria' | 'semanal' | 'mensual'
const singleDate = ref('');
const startDate = ref('');
const endDate = ref('');
const excludedDates = ref([]); // array de strings YYYY-MM-DD

// Horario de corte (tick cada minuto para cruzar el cierre sin remount)
const now = ref(new Date());
let cutoffTickTimer = null;
const cutoffTime = computed(() => configStore.orderCutoff);
const minOrderDate = computed(() => getFirstAvailableDate(cutoffTime.value, now.value));
const maxEndDate = computed(() => getMaxEndDateForPeriod(periodicity.value, startDate.value));
const mealHours = computed(() => resolveMealHours(configStore.mealHours));

function buildEmptySelectedMeals(meals = mealHours.value) {
  return Object.fromEntries((meals || []).map((m) => [m.id, []]));
}

// Viandas seleccionadas: { [mealId]: [personId1, personId2, ...] }
// El orden del array respeta el orden en que fueron tildadas para el cupo
const selectedMeals = ref(buildEmptySelectedMeals());

// Conflictos 409 devueltos por la API
const conflictDates = ref([]); // [{ date, request_id }]
const residentConflict = ref(null);

// Cálculo de si la fecha seleccionada está abierta
const isCurrentDateOpen = computed(() => {
  if (periodicity.value === 'diaria') {
    return isOrderDateOpen(singleDate.value, cutoffTime.value, now.value);
  }
  // En semanal o mensual, chequeamos los días que efectivamente se van a cargar
  const activeDays = targetDays.value;
  if (activeDays.length === 0) return false;
  return activeDays.every((d) => isOrderDateOpen(d, cutoffTime.value, now.value));
});

// Lista de días que abarca el período menos los excluidos
const targetDays = computed(() => {
  let range = [];
  if (periodicity.value === 'diaria') {
    if (singleDate.value) range = [singleDate.value];
  } else if (startDate.value && endDate.value && startDate.value <= endDate.value) {
    range = getDatesInRange(startDate.value, endDate.value);
  }
  return range.filter((d) => !excludedDates.value.includes(d));
});

// Estimación en vivo de cupos regulares vs excepciones (no estimar si falló la carga)
const estimates = computed(() => {
  if (!quotasLoaded.value) return {};
  return estimateQuotaConditions(selectedMeals.value, quotas.value);
});

// Desglose en vivo de viandas seleccionadas por tipo de menú (General, Vegetariano, etc.)
const menuCounts = computed(() => {
  return estimateMenuCounts(selectedMeals.value, personnelList.value);
});

// Carga todo el personal del sector paginando según itemsPerPage de configuración
async function loadAllSectorPersonnel(sectorId) {
  const perPage = configStore.itemsPerPage || 25;
  return fetchAllPages((page) => getSectorPersonnel(sectorId, { page, perPage }));
}

async function loadInitialData() {
  const sectorId = sessionStore.user?.sector?.id;
  if (!sectorId) {
    loading.value = false;
    loadError.value = 'No hay sector asignado a tu usuario.';
    return;
  }

  loading.value = true;
  loadError.value = '';
  quotasLoaded.value = false;

  // Fecha inicial por defecto: primera fecha abierta
  const firstOpen = getFirstAvailableDate(cutoffTime.value, now.value);
  if (!singleDate.value) {
    singleDate.value = firstOpen;
    startDate.value = firstOpen;
    endDate.value = addDays(firstOpen, 6);
  }

  try {
    const [personnelRes, quotasRes, typesRes, menusRes] = await Promise.allSettled([
      loadAllSectorPersonnel(sectorId),
      getSectorQuotas(),
      listPersonnelTypes(),
      listMenuTypes(),
    ]);

    if (personnelRes.status === 'fulfilled') {
      personnelList.value = unwrapDataArray(personnelRes.value);
    } else {
      const reason = personnelRes.reason;
      const msg = messageForApiError(reason, 'No se pudo cargar el personal del sector.');
      if (isRetryableApiError(reason)) {
        loadError.value = msg;
        return;
      }
      feedback.error(msg);
    }

    if (quotasRes.status === 'fulfilled') {
      quotas.value = unwrapDataArray(quotasRes.value);
      quotasLoaded.value = true;
    } else {
      quotas.value = [];
      const msg = messageForApiError(
        quotasRes.reason,
        'No se pudieron cargar los cupos del sector.',
      );
      if (isRetryableApiError(quotasRes.reason)) {
        loadError.value = msg;
        return;
      }
      feedback.error(msg);
    }

    if (typesRes.status === 'fulfilled') {
      const typesList = typesRes.value;
      const resType = typesList.find((t) => t.name?.toLowerCase() === 'residente');
      if (resType) residenteTypeId.value = resType.id;
      const fType = typesList.find((t) => t.name?.toLowerCase() === 'personal fijo');
      if (fType) fijoTypeId.value = fType.id;
    }

    if (menusRes.status === 'fulfilled') {
      menuTypes.value = menusRes.value;
    }

    // Si viene en modo edición (?edit=ID), precargar los datos del pedido
    if (editingOrderId.value) {
      try {
        const existing = await getOrder(editingOrderId.value);
        if (existing) {
          periodicity.value = 'diaria';
          singleDate.value = existing.load_date;

          const loadedMeals = buildEmptySelectedMeals();
          for (const req of existing.requests || []) {
            const mId = req.meal_type_id;
            const pId = req.personnel_id;
            if (!loadedMeals[mId]) {
              loadedMeals[mId] = [];
            }
            if (!loadedMeals[mId].includes(pId)) {
              loadedMeals[mId].push(pId);
            }
            // Fuera del sector: el detalle del pedido ya trae nombre/DNI/menú (sin N+1).
            if (!personnelList.value.some((p) => p.id === pId)) {
              personnelList.value.push({
                id: pId,
                first_name: req.personnel_first_name || '',
                last_name: req.personnel_last_name || '',
                dni: req.personnel_dni || '',
                menu_type: { id: req.menu_type_id, name: req.menu_type },
                personnel_type: { name: 'Residente' },
                is_resident: true,
              });
            }
          }
          selectedMeals.value = loadedMeals;
        }
      } catch (err) {
        if (isRetryableApiError(err)) {
          loadError.value = messageForApiError(err, 'No se pudo cargar el pedido para edición.');
          return;
        }
        feedback.error(messageForApiError(err, 'No se pudo cargar el pedido para edición.'));
      }
    } else {
      selectedMeals.value = buildEmptySelectedMeals();
    }
  } catch (error) {
    const msg = messageForApiError(error, 'Error al cargar datos del sector.');
    if (isRetryableApiError(error)) {
      loadError.value = msg;
    } else {
      feedback.error(msg);
    }
  } finally {
    loading.value = false;
  }
}

onMounted(() => {
  loadInitialData();
  cutoffTickTimer = setInterval(() => {
    now.value = new Date();
  }, 60_000);
});

onUnmounted(() => {
  if (cutoffTickTimer) clearInterval(cutoffTickTimer);
});

watch(
  () => route.query.edit,
  (newVal, oldVal) => {
    if (newVal !== oldVal) {
      conflictDates.value = [];
      residentConflict.value = null;
      if (!newVal) {
        singleDate.value = getFirstAvailableDate(cutoffTime.value, now.value);
      }
      loadInitialData();
    }
  },
);

// Cuando cambia la periodicidad, ajustamos las fechas por defecto
watch(periodicity, (newVal) => {
  conflictDates.value = [];
  residentConflict.value = null;
  const base = getFirstAvailableDate(cutoffTime.value, now.value);
  if (newVal === 'semanal') {
    startDate.value = base;
    endDate.value = addDays(base, 6);
    excludedDates.value = [];
  } else if (newVal === 'mensual') {
    const [y, m] = base.split('-').map(Number);
    startDate.value = base;
    // Último día de ese mes calendario (mes 1-based como segundo argumento de Date da el último día del mes)
    const lastDay = new Date(y, m, 0).getDate();
    const monthStr = String(m).padStart(2, '0');
    endDate.value = `${y}-${monthStr}-${String(lastDay).padStart(2, '0')}`;
    excludedDates.value = [];
  }
});

// Cuando cambia startDate en semanal o mensual, aseguramos que endDate no supere el tope
watch(startDate, (newStart) => {
  if (!newStart) return;
  const maxDate = getMaxEndDateForPeriod(periodicity.value, newStart);
  if (maxDate && (!endDate.value || endDate.value < newStart || endDate.value > maxDate)) {
    endDate.value = maxDate;
  }
});

// Manejo de checkboxes de comida
function handleToggleMeal({ mealId, personId }) {
  fieldErrors.value.meals = '';
  const list = [...(selectedMeals.value[mealId] || [])];
  const idx = list.indexOf(personId);
  if (idx >= 0) {
    list.splice(idx, 1);
  } else {
    list.push(personId);
  }
  selectedMeals.value[mealId] = list;
}

// Acción masiva: marcar/desmarcar comida para todos (en Almuerzo excluye residentes rotativos)
function handleSelectAllMeal(mealId) {
  fieldErrors.value.meals = '';
  const currentList = selectedMeals.value[mealId] || [];
  const mealObj = mealHours.value.find((m) => m.id === mealId);
  const isLunch = isLunchMeal(mealObj);
  const targetPeople = isLunch
    ? personnelList.value.filter((p) => !isResidentPerson(p))
    : personnelList.value;
  const allIds = targetPeople.map((p) => p.id);
  const allSelected =
    allIds.length > 0 ? allIds.every((id) => currentList.includes(id)) : currentList.length > 0;

  if (allSelected) {
    selectedMeals.value[mealId] = [];
  } else {
    // Conserva los ya tildados al principio y suma los que faltan al final
    const merged = [...currentList];
    for (const id of allIds) {
      if (!merged.includes(id)) merged.push(id);
    }
    selectedMeals.value[mealId] = merged;
  }
}

// Acción masiva: marcar/desmarcar comidas para una persona (3 comidas sin almuerzo en residentes)
function handleSelectAllPerson(personId) {
  fieldErrors.value.meals = '';
  const person = personnelList.value.find((p) => p.id === personId);
  const isRes = isResidentPerson(person);
  const targetIds = mealHours.value.filter((m) => !(isRes && isLunchMeal(m))).map((m) => m.id);
  const hasAll = targetIds.every((mId) => (selectedMeals.value[mId] || []).includes(personId));

  mealHours.value.forEach((m) => {
    const mId = m.id;
    const list = [...(selectedMeals.value[mId] || [])];
    const idx = list.indexOf(personId);
    if (hasAll) {
      if (idx >= 0) list.splice(idx, 1);
    } else if (targetIds.includes(mId)) {
      if (idx < 0) list.push(personId);
    }
    selectedMeals.value[mId] = list;
  });
}

// Incorporar un Residente encontrado en el modal
function handleAddResident(resident) {
  if (!personnelList.value.some((p) => p.id === resident.id)) {
    personnelList.value.push(resident);
  }
  showResidentModal.value = false;
  feedback.success(
    `Residente ${resident.first_name} ${resident.last_name} incorporado a la lista.`,
  );
}

// Quitar un Residente de la lista actual
function handleRemoveResident(personId) {
  personnelList.value = personnelList.value.filter((p) => p.id !== personId);
  mealHours.value.forEach((m) => {
    selectedMeals.value[m.id] = (selectedMeals.value[m.id] || []).filter((id) => id !== personId);
  });
}

// Recarga el personal del sector preservando los residentes agregados a la grilla
async function reloadSectorPersonnelPreservingResidents() {
  const sectorId = sessionStore.user?.sector?.id;
  if (!sectorId) return;

  const keptResidents = personnelList.value.filter((p) => isResidentPerson(p));

  const sectorPeople = await loadAllSectorPersonnel(sectorId);
  const byId = new Map(sectorPeople.map((p) => [p.id, p]));

  // Los residentes sumados manualmente no son del sector: se reincorporan a la grilla
  for (const r of keptResidents) {
    if (!byId.has(r.id)) byId.set(r.id, r);
  }

  personnelList.value = Array.from(byId.values());
}

function requireAssignedSector() {
  const sector = sessionStore.user?.sector;
  if (!sector?.id) {
    feedback.error('No hay sector asignado. No se puede gestionar personal fijo.');
    return null;
  }
  return sector;
}

// Abrir modal para crear personal fijo
function openCreatePersonnelModal() {
  if (!requireAssignedSector()) return;
  personnelToEdit.value = null;
  showPersonnelModal.value = true;
}

// Abrir modal para editar personal fijo
function handleEditPersonnel(person) {
  if (!requireAssignedSector()) return;
  personnelToEdit.value = person;
  showPersonnelModal.value = true;
}

// Al guardar personal fijo (alta o edición)
async function handlePersonnelSaved({ isEditing }) {
  try {
    await reloadSectorPersonnelPreservingResidents();
  } catch (e) {
    console.error('Error al recargar personal:', e);
  }
  feedback.success(
    isEditing
      ? 'Ficha de personal actualizada correctamente.'
      : 'Personal fijo registrado exitosamente en tu sector.',
  );
}

// Solicitar confirmación para dar de baja personal fijo
function handleDeletePersonnel(person) {
  personToDelete.value = person;
  showDeleteConfirm.value = true;
}

// Confirmar baja/eliminación
async function confirmDeletePersonnel() {
  if (deletingPersonnel.value || !personToDelete.value) return;
  deletingPersonnel.value = true;
  try {
    await deletePersonnel(personToDelete.value.id);
    const pId = personToDelete.value.id;
    // Quitar de las comidas seleccionadas si estaba tildado
    mealHours.value.forEach((m) => {
      selectedMeals.value[m.id] = (selectedMeals.value[m.id] || []).filter((id) => id !== pId);
    });
    // Recargar la lista de personal preservando residentes
    await reloadSectorPersonnelPreservingResidents();
    feedback.success('Ficha de personal dada de baja exitosamente.');
    showDeleteConfirm.value = false;
    personToDelete.value = null;
  } catch (err) {
    feedback.error(messageForApiError(err, 'No se pudo dar de baja la ficha de personal.'));
  } finally {
    deletingPersonnel.value = false;
  }
}

// Toggle de exclusión de día puntual en semanal/mensual
function toggleExcludeDay(dateStr) {
  fieldErrors.value.period = '';
  const idx = excludedDates.value.indexOf(dateStr);
  if (idx >= 0) {
    excludedDates.value.splice(idx, 1);
  } else {
    excludedDates.value.push(dateStr);
  }
}

watch([singleDate, startDate, endDate, periodicity], () => {
  fieldErrors.value.period = '';
  if (periodicity.value === 'diaria') {
    excludedDates.value = [];
  } else if (startDate.value && endDate.value && startDate.value <= endDate.value) {
    const range = new Set(getDatesInRange(startDate.value, endDate.value));
    excludedDates.value = excludedDates.value.filter((d) => range.has(d));
  } else {
    excludedDates.value = [];
  }
});

// Envío del pedido a la API
async function handleSubmit() {
  if (submitting.value) return;
  conflictDates.value = [];
  residentConflict.value = null;
  fieldErrors.value = { meals: '', period: '' };

  // Validación: al menos una vianda seleccionada
  const totalSelected = Object.values(selectedMeals.value).reduce(
    (acc, l) => acc + (l?.length || 0),
    0,
  );
  if (totalSelected === 0) {
    fieldErrors.value.meals =
      'Debés seleccionar al menos una comida en la grilla para registrar el pedido.';
    feedback.error('Debés seleccionar al menos una comida para alguna persona.');
    return;
  }

  // Validación de días a cargar
  if (targetDays.value.length === 0) {
    fieldErrors.value.period =
      'No hay días válidos para registrar. No podés excluir todos los días del período seleccionado.';
    feedback.error('No hay días válidos para registrar (excluiste todos los días del período).');
    return;
  }

  // Validación de topes de rango según periodicidad (alineado con period_range_is_valid)
  if (
    periodicity.value !== 'diaria' &&
    !isPeriodRangeValid(periodicity.value, startDate.value, endDate.value)
  ) {
    const msg =
      periodicity.value === 'semanal'
        ? 'La periodicidad semanal no puede superar los 7 días corridos.'
        : 'La periodicidad mensual debe corresponder al mismo mes calendario.';
    fieldErrors.value.period = msg;
    feedback.error(msg);
    return;
  }

  // Construcción del payload
  const payload = {
    periodicity: periodicity.value,
    meal_data: selectedMeals.value,
  };

  if (periodicity.value === 'diaria') {
    payload.date = singleDate.value;
  } else {
    payload.start_date = startDate.value;
    payload.end_date = endDate.value;
    const validRange = new Set(getDatesInRange(startDate.value, endDate.value));
    const cleanExcluded = excludedDates.value.filter((d) => validRange.has(d));
    if (cleanExcluded.length > 0) {
      payload.excluded_dates = cleanExcluded;
    }
  }

  submitting.value = true;
  try {
    let res;
    if (isEditing.value) {
      res = await updateOrder(editingOrderId.value, payload);
      feedback.success(res.message || 'Pedido modificado con éxito.');
    } else {
      res = await createOrders(payload);
      feedback.success(res.message || 'Pedidos registrados con éxito.');
    }
    router.push({ name: 'jefe-historial' });
  } catch (error) {
    // 409 / 400 con fields: UI propia (conflictDates, residentConflict, corte)
    if (error.status === 409) {
      if (error.fields?.dates && Array.isArray(error.fields.dates)) {
        conflictDates.value = error.fields.dates;
      } else if (error.fields?.person_id) {
        residentConflict.value =
          error.message || 'Conflicto con un residente ya asignado en otro sector.';
      } else {
        feedback.error(messageForApiError(error, 'Conflicto al crear pedido.'));
      }
    } else if (error.status === 400 && error.fields?.dates) {
      // API: fields.dates = lista de YYYY-MM-DD (OrderCutoffError)
      fieldErrors.value.period = `Horario de corte superado para: ${error.fields.dates
        .map(toDisplayDate)
        .join(', ')}.`;
      feedback.error(fieldErrors.value.period);
    } else {
      feedback.error(messageForApiError(error, 'No se pudo guardar el pedido.'));
    }
  } finally {
    submitting.value = false;
  }
}
</script>

<template>
  <div class="container-fluid py-3">
    <!-- Encabezado con título y sector -->
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
      <div>
        <h1 class="h3 mb-0">
          {{
            isEditing
              ? singleDate
                ? `Editar Pedido del ${toDisplayDate(singleDate)}`
                : 'Editar Pedido'
              : 'Carga de Pedidos de Comida'
          }}
        </h1>
        <div class="text-muted small">
          Sector a cargo:
          <span class="badge badge-role fs-6">
            {{ sessionStore.user?.sector?.name || 'Sin sector asignado' }}
          </span>
        </div>
      </div>
      <div class="d-flex gap-2">
        <button type="button" class="btn btn-primary" @click="openCreatePersonnelModal">
          + Nuevo personal fijo
        </button>
        <button type="button" class="btn btn-outline-primary" @click="showResidentModal = true">
          + Buscar y sumar residente
        </button>
      </div>
    </div>

    <!-- Banner Informativo de Edición -->
    <div
      v-if="isEditing"
      class="alert alert-info py-2 mb-3 small d-flex justify-content-between align-items-center shadow-sm"
    >
      <span>
        Modificando pedido del día <strong>{{ toDisplayDate(singleDate) }}</strong
        >. Podés cambiar comensales o comidas antes del horario de corte.
      </span>
      <router-link :to="{ name: 'jefe-pedidos' }" class="btn btn-sm btn-outline-secondary py-0">
        Cancelar edición
      </router-link>
    </div>

    <!-- Banner de Horario de Corte -->
    <CutoffBanner
      :cutoff-time="cutoffTime"
      :is-open="isCurrentDateOpen"
      :selected-date-display="periodicity === 'diaria' ? toDisplayDate(singleDate) : ''"
    />

    <!-- Alertas de Conflicto 409 (Fechas existentes o residente duplicado) -->
    <div v-if="conflictDates.length > 0" class="alert alert-warning shadow-sm mb-3">
      <div class="fw-bold mb-1">Ya existen pedidos registrados para las siguientes fechas:</div>
      <ul class="mb-2 ps-3">
        <li v-for="c in conflictDates" :key="c.date" class="py-1">
          <span
            >Fecha: <strong>{{ toDisplayDate(c.date) }}</strong></span
          >
          <router-link
            v-if="c.request_id"
            :to="{ name: 'jefe-pedidos', query: { edit: c.request_id } }"
            class="btn btn-sm btn-outline-secondary ms-2 py-0"
          >
            Ver o editar pedido existente
          </router-link>
        </li>
      </ul>
      <div class="small text-muted">
        Para no sobrescribir información, la carga no se registró. Podés abrir los pedidos
        existentes para modificarlos.
      </div>
    </div>

    <div v-if="residentConflict" class="alert alert-warning mb-3">
      <strong>Conflicto con Residente:</strong> {{ residentConflict }}
    </div>

    <LoadingBlock v-if="loading" text="Cargando personal y cupos del sector..." />

    <EmptyState
      v-else-if="loadError"
      title="No se pudieron cargar los datos"
      :description="loadError"
    >
      <template #action>
        <button type="button" class="btn btn-sm btn-primary mt-2" @click="loadInitialData">
          Reintentar
        </button>
      </template>
    </EmptyState>

    <div v-else>
      <div v-if="mealHours.length === 0" class="alert alert-warning mb-3" role="alert">
        No se encontraron tipos de comida configurados en el sistema. Verificá la configuración
        general o recargá la página.
      </div>

      <!-- Selector de Periodicidad y Fechas -->
      <div class="card mb-3 shadow-sm border-0">
        <div class="card-body p-3">
          <div class="row g-3 align-items-start">
            <!-- Selector de tipo de periodicidad -->
            <div class="col-md-3">
              <label for="pedido-periodicidad" class="form-label fw-semibold">Periodicidad</label>
              <select
                id="pedido-periodicidad"
                v-model="periodicity"
                class="form-select"
                :disabled="isEditing"
              >
                <option value="diaria">Diaria (1 día)</option>
                <option value="semanal">Semanal (hasta 7 días)</option>
                <option value="mensual">Mensual (mes completo)</option>
              </select>
            </div>

            <!-- Input fecha única para carga diaria -->
            <div v-if="periodicity === 'diaria'" class="col-md-4">
              <label for="pedido-fecha" class="form-label fw-semibold">Fecha del pedido</label>
              <input
                id="pedido-fecha"
                v-model="singleDate"
                type="date"
                class="form-control"
                :min="minOrderDate"
              />
              <div class="form-text small">
                {{ getDayName(singleDate) }} - {{ toDisplayDate(singleDate) }}
              </div>
            </div>

            <!-- Inputs rango para semanal o mensual -->
            <template v-else>
              <div class="col-md-3">
                <label for="pedido-desde" class="form-label fw-semibold">Desde</label>
                <input
                  id="pedido-desde"
                  v-model="startDate"
                  type="date"
                  class="form-control"
                  :min="minOrderDate"
                />
              </div>
              <div class="col-md-3">
                <label for="pedido-hasta" class="form-label fw-semibold">Hasta</label>
                <input
                  id="pedido-hasta"
                  v-model="endDate"
                  type="date"
                  class="form-control"
                  :min="startDate || minOrderDate"
                  :max="maxEndDate"
                />
                <div class="form-text small">
                  {{
                    periodicity === 'semanal' ? 'Máximo 7 días corridos' : 'Mismo mes calendario'
                  }}
                </div>
              </div>
            </template>
          </div>

          <!-- Días a excluir en semanal o mensual -->
          <div
            v-if="periodicity !== 'diaria' && targetDays.length > 0"
            class="mt-3 pt-3 border-top"
          >
            <label class="form-label fw-semibold small d-block">
              Días incluidos en el lote (hacé clic en un día para excluirlo si es franco o fin de
              semana):
            </label>
            <div class="d-flex flex-wrap gap-2">
              <button
                v-for="d in getDatesInRange(startDate, endDate)"
                :key="d"
                type="button"
                class="btn btn-sm"
                :class="
                  excludedDates.includes(d)
                    ? 'btn-outline-danger text-decoration-line-through'
                    : 'btn-outline-primary'
                "
                @click="toggleExcludeDay(d)"
              >
                {{ getDayName(d).slice(0, 3) }} {{ toDisplayDate(d) }}
                <span v-if="excludedDates.includes(d)">(Excluido)</span>
              </button>
            </div>
            <div class="small text-muted mt-1">
              Total de pedidos que se registrarán: <strong>{{ targetDays.length }} días</strong>.
            </div>
          </div>

          <!-- Mensaje de error si se excluyeron todos los días -->
          <div v-if="fieldErrors.period" class="alert alert-danger py-2 mt-3 mb-0 small">
            {{ fieldErrors.period }}
          </div>
        </div>
      </div>

      <!-- Resumen de Cupos y Estimaciones en vivo -->
      <div v-if="!quotasLoaded" class="alert alert-warning py-2 small mb-3">
        No se pudieron cargar los cupos del sector. La estimación Regular/Excepción no está
        disponible hasta que se puedan obtener.
      </div>
      <QuotaSummary
        v-else
        :meal-hours="mealHours"
        :estimates="estimates"
        :menu-counts="menuCounts"
      />

      <!-- Grilla interactiva de comidas -->
      <PersonMealGrid
        :personnel-list="personnelList"
        :meal-hours="mealHours"
        :selected-meals="selectedMeals"
        :estimates="estimates"
        :disabled="submitting || !isCurrentDateOpen"
        @toggle-meal="handleToggleMeal"
        @select-all-meal="handleSelectAllMeal"
        @select-all-person="handleSelectAllPerson"
        @remove-resident="handleRemoveResident"
        @edit-personnel="handleEditPersonnel"
        @delete-personnel="handleDeletePersonnel"
      />

      <!-- Mensaje de error si no se seleccionó ninguna vianda -->
      <div v-if="fieldErrors.meals" class="alert alert-danger py-2 my-2 small">
        {{ fieldErrors.meals }}
      </div>

      <!-- Vista previa detallada por día para pedidos semanales o mensuales -->
      <OrderPreviewByDay
        v-if="periodicity !== 'diaria'"
        :target-days="targetDays"
        :selected-meals="selectedMeals"
        :personnel-list="personnelList"
        :meal-hours="mealHours"
      />

      <!-- Botón de Confirmación -->
      <div class="d-flex justify-content-between align-items-center mt-3 pt-2">
        <router-link :to="{ name: 'jefe-historial' }" class="btn btn-outline-secondary">
          Volver al historial
        </router-link>
        <button
          type="button"
          class="btn btn-primary px-4 py-2 fs-6 fw-semibold"
          :disabled="submitting || !isCurrentDateOpen || targetDays.length === 0"
          @click="handleSubmit"
        >
          <span v-if="submitting" class="spinner-border spinner-border-sm me-1"></span>
          {{
            submitting
              ? 'Guardando...'
              : isEditing
                ? 'Guardar Modificaciones'
                : 'Confirmar y Guardar Pedido'
          }}
        </button>
      </div>
    </div>

    <!-- Modal para buscar e incorporar Residentes -->
    <ResidentSearch
      :show="showResidentModal"
      :residente-type-id="residenteTypeId"
      :existing-person-ids="personnelList.map((p) => p.id)"
      @close="showResidentModal = false"
      @add-resident="handleAddResident"
    />

    <!-- Modal para crear o editar Personal Fijo -->
    <PersonnelFixedForm
      :show="showPersonnelModal"
      :person="personnelToEdit"
      :sector="sessionStore.user?.sector ?? null"
      :personnel-type-id="fijoTypeId"
      :menu-types="menuTypes"
      @close="showPersonnelModal = false"
      @saved="handlePersonnelSaved"
    />

    <!-- Diálogo de confirmación para eliminar o dar de baja Personal Fijo -->
    <ConfirmDialog
      v-if="showDeleteConfirm"
      title="Dar de baja Personal Fijo"
      :message="`¿Estás seguro de que deseás eliminar o dar de baja a ${personToDelete?.last_name}, ${personToDelete?.first_name} (DNI ${personToDelete?.dni}) de tu sector?`"
      confirm-text="Dar de baja"
      :pending="deletingPersonnel"
      @confirm="confirmDeletePersonnel"
      @cancel="showDeleteConfirm = false"
    />
  </div>
</template>
