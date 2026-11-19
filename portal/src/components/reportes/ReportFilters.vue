<script setup>
import { ORDER_CONDITION_OPTIONS, ORDER_STATUS_OPTIONS } from '../../utils/catalogs.js';

defineProps({
  startDate: { type: String, default: '' },
  endDate: { type: String, default: '' },
  sectorId: { type: [String, Number], default: '' },
  mealTypeId: { type: [String, Number], default: '' },
  menuTypeId: { type: [String, Number], default: '' },
  condition: { type: String, default: '' },
  status: { type: String, default: '' },
  startDateError: { type: String, default: '' },
  endDateError: { type: String, default: '' },
  sectors: { type: Array, default: () => [] },
  mealTypes: { type: Array, default: () => [] },
  menuTypes: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
  /** Deshabilita Aplicar/Limpiar sin mostrar «Consultando...» (p. ej. evolución en curso). */
  busy: { type: Boolean, default: false },
  hasActiveFilters: { type: Boolean, default: false },
  catalogsLoading: { type: Boolean, default: false },
});

const emit = defineEmits([
  'update:startDate',
  'update:endDate',
  'update:sectorId',
  'update:mealTypeId',
  'update:menuTypeId',
  'update:condition',
  'update:status',
  'apply',
  'clear',
]);
</script>

<template>
  <div class="card border-0 shadow-sm mb-4">
    <div class="card-body p-3 p-md-4">
      <p v-if="catalogsLoading" class="small text-secondary mb-3" role="status">
        <span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>
        Cargando sectores y menús...
      </p>

      <form
        lang="es-AR"
        novalidate
        :aria-busy="loading ? 'true' : undefined"
        @submit.prevent="emit('apply')"
      >
        <fieldset class="border-0 p-0 m-0">
          <legend class="h5 mb-3 float-none w-auto px-0">Filtros de reportes</legend>

          <div class="row g-3">
            <div class="col-12 col-sm-6 col-lg-4">
              <label for="reportStartDate" class="form-label">Desde</label>
              <input
                id="reportStartDate"
                type="date"
                class="form-control"
                lang="es-AR"
                :class="{ 'is-invalid': startDateError }"
                :value="startDate"
                :max="endDate || undefined"
                :aria-invalid="startDateError ? 'true' : undefined"
                :aria-describedby="startDateError ? 'reportStartDateError' : undefined"
                :required="true"
                @input="emit('update:startDate', $event.target.value)"
              />
              <div v-if="startDateError" id="reportStartDateError" class="invalid-feedback">
                {{ startDateError }}
              </div>
            </div>

            <div class="col-12 col-sm-6 col-lg-4">
              <label for="reportEndDate" class="form-label">Hasta</label>
              <input
                id="reportEndDate"
                type="date"
                class="form-control"
                lang="es-AR"
                :class="{ 'is-invalid': endDateError }"
                :value="endDate"
                :min="startDate || undefined"
                :aria-invalid="endDateError ? 'true' : undefined"
                :aria-describedby="endDateError ? 'reportEndDateError' : undefined"
                :required="true"
                @input="emit('update:endDate', $event.target.value)"
              />
              <div v-if="endDateError" id="reportEndDateError" class="invalid-feedback">
                {{ endDateError }}
              </div>
            </div>

            <div class="col-12 col-sm-6 col-lg-4">
              <label for="reportSector" class="form-label">Sector</label>
              <select
                id="reportSector"
                class="form-select"
                :value="sectorId"
                :disabled="catalogsLoading"
                :aria-busy="catalogsLoading ? 'true' : undefined"
                @change="emit('update:sectorId', $event.target.value)"
              >
                <option value="">Todos los sectores</option>
                <option v-for="sector in sectors" :key="sector.id" :value="sector.id">
                  {{ sector.name }}
                </option>
              </select>
            </div>

            <div class="col-12 col-sm-6 col-lg-4">
              <label for="reportMeal" class="form-label">Comida</label>
              <select
                id="reportMeal"
                class="form-select"
                :value="mealTypeId"
                @change="emit('update:mealTypeId', $event.target.value)"
              >
                <option value="">Todas las comidas</option>
                <option v-for="meal in mealTypes" :key="meal.id" :value="meal.id">
                  {{ meal.name }}
                </option>
              </select>
            </div>

            <div class="col-12 col-sm-6 col-lg-4">
              <label for="reportMenu" class="form-label">Menú</label>

              <select
                id="reportMenu"
                class="form-select"
                :value="menuTypeId"
                :disabled="catalogsLoading"
                :aria-busy="catalogsLoading ? 'true' : undefined"
                @change="emit('update:menuTypeId', $event.target.value)"
              >
                <option value="">Todos los menús</option>
                <option v-for="menu in menuTypes" :key="menu.id" :value="menu.id">
                  {{ menu.name }}
                </option>
              </select>
            </div>

            <div class="col-12 col-sm-6 col-lg-4">
              <label for="reportCondition" class="form-label">Condición</label>
              <select
                id="reportCondition"
                class="form-select"
                :value="condition"
                @change="emit('update:condition', $event.target.value)"
              >
                <option value="">Todas</option>
                <option v-for="opt in ORDER_CONDITION_OPTIONS" :key="opt.value" :value="opt.value">
                  {{ opt.label }}
                </option>
              </select>
            </div>

            <div class="col-12 col-sm-6 col-lg-4">
              <label for="reportStatus" class="form-label">Estado del pedido</label>
              <select
                id="reportStatus"
                class="form-select"
                :value="status"
                @change="emit('update:status', $event.target.value)"
              >
                <option value="">Todos los estados</option>
                <option v-for="opt in ORDER_STATUS_OPTIONS" :key="opt.value" :value="opt.value">
                  {{ opt.label }}
                </option>
              </select>
            </div>
          </div>

          <div class="d-flex flex-wrap justify-content-end gap-2 mt-4">
            <button
              type="button"
              class="btn btn-outline-secondary"
              style="min-width: 0"
              :disabled="loading || busy || !hasActiveFilters"
              @click="emit('clear')"
            >
              Limpiar filtros
            </button>

            <button
              type="submit"
              class="btn btn-primary"
              style="min-width: 0"
              :disabled="loading || busy"
            >
              {{ loading ? 'Consultando...' : 'Aplicar filtros' }}
            </button>
          </div>
        </fieldset>
      </form>
    </div>
  </div>
</template>
