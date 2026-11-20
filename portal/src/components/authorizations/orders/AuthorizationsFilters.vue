<script setup>
import { ORDER_CONDITION_OPTIONS } from '../../../utils/catalogs.js';
import { toDisplayDate } from '../../../utils/dates.js';

defineProps({
  startDate: {
    type: String,
    required: true,
  },
  endDate: {
    type: String,
    required: true,
  },
  sectorId: {
    type: [String, Number],
    default: '',
  },
  mealTypeId: {
    type: [String, Number],
    default: '',
  },
  menuTypeId: {
    type: [String, Number],
    default: '',
  },
  condition: {
    type: String,
    default: '',
  },
  status: {
    type: String,
    default: 'confirmado',
  },
  viewMode: {
    type: String,
    default: 'day',
  },
  periodLabel: {
    type: String,
    required: true,
  },
  sectors: {
    type: Array,
    default: () => [],
  },
  mealTypes: {
    type: Array,
    default: () => [],
  },
  menuTypes: {
    type: Array,
    default: () => [],
  },
  activeDates: {
    type: Array,
    default: () => [],
  },
  datesError: {
    type: String,
    default: '',
  },
});

const emit = defineEmits([
  'update:viewMode',
  'update:startDate',
  'update:endDate',
  'update:sectorId',
  'update:mealTypeId',
  'update:menuTypeId',
  'update:condition',
  'update:status',
  'navigate',
  'today',
  'change',
  'quick-date',
  'retry-dates',
]);
</script>

<template>
  <div class="card border-0 shadow-sm mb-4">
    <div class="card-body p-3 p-md-4">
      <!-- Barra de Modos: Diario / Semanal y Navegación de Períodos -->
      <div
        class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3 pb-3 border-bottom"
      >
        <div class="btn-group btn-group-sm" role="group" aria-label="Modo de Vista">
          <button
            type="button"
            class="btn"
            :class="viewMode === 'day' ? 'btn-primary' : 'btn-outline-secondary'"
            @click="emit('update:viewMode', 'day')"
          >
            Vista Diaria
          </button>
          <button
            type="button"
            class="btn"
            :class="viewMode === 'week' ? 'btn-primary' : 'btn-outline-secondary'"
            @click="emit('update:viewMode', 'week')"
          >
            Vista Semanal
          </button>
        </div>

        <!-- Controles de Navegación de Período -->
        <div class="d-flex align-items-center gap-2">
          <button
            type="button"
            class="btn btn-sm btn-outline-secondary"
            title="Período anterior"
            @click="emit('navigate', -1)"
          >
            &larr; Anterior
          </button>
          <button
            type="button"
            class="btn btn-sm btn-outline-secondary"
            title="Ir a Hoy"
            @click="emit('today')"
          >
            Hoy
          </button>
          <button
            type="button"
            class="btn btn-sm btn-outline-secondary"
            title="Período siguiente"
            @click="emit('navigate', 1)"
          >
            Siguiente &rarr;
          </button>
          <span class="badge badge-neutral ms-2 px-3 py-2 font-monospace small">
            {{ periodLabel }}
          </span>
        </div>
      </div>

      <!-- Filtros de Búsqueda -->
      <div class="row g-2 g-md-3 align-items-end">
        <div class="col-6 col-sm-4 col-lg-2">
          <label for="filterStartDate" class="form-label small fw-semibold text-secondary">
            DESDE
          </label>
          <input
            id="filterStartDate"
            :value="startDate"
            type="date"
            class="form-control form-control-sm"
            @input="emit('update:startDate', $event.target.value)"
          />
        </div>

        <div class="col-6 col-sm-4 col-lg-2">
          <label for="filterEndDate" class="form-label small fw-semibold text-secondary">
            HASTA
          </label>
          <input
            id="filterEndDate"
            :value="endDate"
            type="date"
            class="form-control form-control-sm"
            :min="startDate"
            @input="emit('update:endDate', $event.target.value)"
          />
        </div>

        <div class="col-12 col-sm-4 col-lg-2">
          <label for="filterSector" class="form-label small fw-semibold text-secondary">
            SECTOR
          </label>
          <select
            id="filterSector"
            :value="sectorId"
            class="form-select form-select-sm"
            @change="
              emit('update:sectorId', $event.target.value);
              emit('change');
            "
          >
            <option value="">Todos los sectores</option>
            <option v-for="sec in sectors" :key="sec.id" :value="sec.id">
              {{ sec.name }}
            </option>
          </select>
        </div>

        <div class="col-6 col-sm-3 col-lg-2">
          <label for="filterMeal" class="form-label small fw-semibold text-secondary">
            COMIDA
          </label>
          <select
            id="filterMeal"
            :value="mealTypeId"
            class="form-select form-select-sm"
            @change="
              emit('update:mealTypeId', $event.target.value);
              emit('change');
            "
          >
            <option value="">Todas</option>
            <option v-for="meal in mealTypes" :key="meal.id" :value="meal.id">
              {{ meal.name }}
            </option>
          </select>
        </div>

        <div class="col-6 col-sm-3 col-lg-2">
          <label for="filterMenu" class="form-label small fw-semibold text-secondary"> MENÚ </label>
          <select
            id="filterMenu"
            :value="menuTypeId"
            class="form-select form-select-sm"
            @change="
              emit('update:menuTypeId', $event.target.value);
              emit('change');
            "
          >
            <option value="">Todos</option>
            <option v-for="menu in menuTypes" :key="menu.id" :value="menu.id">
              {{ menu.name }}
            </option>
          </select>
        </div>

        <div class="col-6 col-sm-3 col-lg-1" style="min-width: 125px">
          <label for="filterCondition" class="form-label small fw-semibold text-secondary">
            CONDICIÓN
          </label>
          <select
            id="filterCondition"
            :value="condition"
            class="form-select form-select-sm"
            @change="
              emit('update:condition', $event.target.value);
              emit('change');
            "
          >
            <option value="">Todas</option>
            <option v-for="opt in ORDER_CONDITION_OPTIONS" :key="opt.value" :value="opt.value">
              {{ opt.label }}
            </option>
          </select>
        </div>

        <div class="col-6 col-sm-3 col-lg-1" style="min-width: 140px">
          <label for="filterStatus" class="form-label small fw-semibold text-secondary">
            ESTADO
          </label>
          <select
            id="filterStatus"
            :value="status"
            class="form-select form-select-sm"
            @change="
              emit('update:status', $event.target.value);
              emit('change');
            "
          >
            <option value="confirmado">Confirmados</option>
            <option value="en revisión">En revisión</option>
            <option value="autorizado">Autorizados</option>
            <option value="rechazado">Rechazados</option>
            <option value="">Todos</option>
          </select>
        </div>
      </div>

      <!-- Barra rápida de fechas con pedidos registrados -->
      <div v-if="activeDates.length > 0" class="mt-3 pt-3 border-top">
        <span class="small text-secondary me-2 fw-medium">Días con pedidos en el rango:</span>
        <div class="d-inline-flex gap-1 flex-wrap">
          <button
            v-for="d in activeDates"
            :key="d.date"
            type="button"
            class="btn btn-sm rounded-pill"
            :class="
              startDate === d.date && endDate === d.date ? 'btn-primary' : 'btn-outline-secondary'
            "
            :aria-pressed="startDate === d.date && endDate === d.date"
            style="font-size: 0.75rem; padding: 2px 8px"
            @click="emit('quick-date', d.date)"
          >
            {{ toDisplayDate(d.date) }}
            <span
              v-if="(d.pending_count ?? d.pending) > 0"
              class="badge badge-status-review rounded-circle ms-1"
            >
              {{ d.pending_count ?? d.pending }}
            </span>
          </button>
        </div>
      </div>

      <div
        v-else-if="datesError"
        class="mt-3 pt-3 border-top d-flex align-items-center justify-content-between gap-2 small text-danger"
        role="alert"
      >
        <span>{{ datesError }}</span>
        <button
          type="button"
          class="btn btn-sm btn-outline-danger py-0 px-2"
          @click="emit('retry-dates')"
        >
          Reintentar
        </button>
      </div>
    </div>
  </div>
</template>
