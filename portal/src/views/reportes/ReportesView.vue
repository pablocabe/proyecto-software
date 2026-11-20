<script setup>
import { computed, onMounted } from 'vue';

import ReportFilters from '../../components/reportes/ReportFilters.vue';
import ReportKpis from '../../components/reportes/ReportKpis.vue';
import ReportTable from '../../components/reportes/ReportTable.vue';

import ComparisonChart from '../../components/reportes/charts/ComparisonChart.vue';
import SectorChart from '../../components/reportes/charts/SectorChart.vue';
import MenuChart from '../../components/reportes/charts/MenuChart.vue';
import EvolutionChart from '../../components/reportes/charts/EvolutionChart.vue';

import LoadingBlock from '../../components/layout/LoadingBlock.vue';
import EmptyState from '../../components/layout/EmptyState.vue';

import { useConfigurationStore } from '../../stores/configuration.js';
import { resolveMealHours } from '../../utils/mealHours.js';
import { useReportesQuery } from '../../composables/useReportesQuery.js';

const configStore = useConfigurationStore();
const mealTypes = computed(() => resolveMealHours(configStore.mealHours));

const {
  filters,
  hasActiveFilters,
  hasAppliedFilters,
  dateErrors,
  sectors,
  menuTypes,
  catalogsLoading,
  catalogsError,
  catalogsErrorRetryable,
  requestsSummary,
  authorizationsSummary,
  deliveriesSummary,
  sectorSummary,
  evolutionSummary,
  evolutionGrouping,
  evolutionLoading,
  loading,
  exporting,
  reportsError,
  reportsErrorRetryable,
  applyError,
  evolutionError,
  emptyAppliedResults,
  applyFilters,
  loadEvolution,
  exportReport,
  clearFilters,
  retryReports,
  loadCatalogs,
  comparisonColumns,
  comparisonRows,
  mealColumns,
  mealRows,
  menuColumns,
  menuRows,
  authorizationColumns,
  authorizationRows,
  deliveryColumns,
  deliveryRows,
  sectorColumns,
  sectorRows,
  evolutionColumns,
  evolutionRows,
} = useReportesQuery();

onMounted(() => {
  loadCatalogs();
});
</script>

<template>
  <section class="reportes">
    <header class="mb-4">
      <h1>Reportes y estadísticas</h1>
      <p class="text-secondary mb-0">
        Consultá los pedidos, autorizaciones y entregas de comidas del hospital.
      </p>
    </header>

    <EmptyState
      v-if="catalogsError"
      class="mb-4"
      title="No se pudieron cargar los catálogos"
      :description="catalogsError"
    >
      <template v-if="catalogsErrorRetryable" #action>
        <button type="button" class="btn btn-sm btn-primary mt-2" @click="loadCatalogs">
          Reintentar catálogos
        </button>
      </template>
    </EmptyState>

    <ReportFilters
      v-model:start-date="filters.startDate"
      v-model:end-date="filters.endDate"
      v-model:sector-id="filters.sectorId"
      v-model:meal-type-id="filters.mealTypeId"
      v-model:menu-type-id="filters.menuTypeId"
      v-model:condition="filters.condition"
      v-model:status="filters.status"
      :start-date-error="dateErrors.startDate"
      :end-date-error="dateErrors.endDate"
      :sectors="sectors"
      :meal-types="mealTypes"
      :menu-types="menuTypes"
      :catalogs-loading="catalogsLoading"
      :loading="loading"
      :busy="evolutionLoading"
      :has-active-filters="hasActiveFilters"
      @apply="applyFilters"
      @clear="clearFilters"
    />

    <div class="d-flex flex-wrap justify-content-end gap-2 mt-3">
      <div class="dropdown reportes-export">
        <button
          type="button"
          class="btn btn-outline-secondary dropdown-toggle reportes-export__btn"
          data-bs-toggle="dropdown"
          data-bs-display="static"
          aria-expanded="false"
          aria-haspopup="true"
          :disabled="loading || evolutionLoading || exporting || !hasAppliedFilters"
        >
          <span
            v-if="exporting"
            class="spinner-border spinner-border-sm me-2"
            aria-hidden="true"
          ></span>
          <span v-if="exporting" class="visually-hidden" role="status">Exportando. </span>
          Exportar CSV
        </button>

        <ul class="dropdown-menu dropdown-menu-end shadow border-0 reportes-export__menu">
          <li>
            <h6 class="dropdown-header text-wrap mb-0">
              Totales + desglose por comida y menú, con los filtros del último «Aplicar». No incluye
              sector ni evolución día/semana/mes (eso se ve en pantalla).
            </h6>
          </li>
          <li><hr class="dropdown-divider" /></li>
          <li>
            <button
              type="button"
              class="dropdown-item py-2"
              :disabled="loading || evolutionLoading || exporting || !hasAppliedFilters"
              @click="exportReport('requests')"
            >
              <div class="fw-semibold">Resumen de pedidos</div>
              <div class="small text-muted">Totales, por comida y por menú</div>
            </button>
          </li>
          <li>
            <button
              type="button"
              class="dropdown-item py-2"
              :disabled="loading || evolutionLoading || exporting || !hasAppliedFilters"
              @click="exportReport('authorizations')"
            >
              <div class="fw-semibold">Resumen de autorizaciones</div>
              <div class="small text-muted">Totales, por comida y por menú</div>
            </button>
          </li>
          <li>
            <button
              type="button"
              class="dropdown-item py-2"
              :disabled="loading || evolutionLoading || exporting || !hasAppliedFilters"
              @click="exportReport('deliveries')"
            >
              <div class="fw-semibold">Resumen de entregas</div>
              <div class="small text-muted">Totales, por comida y por menú</div>
            </button>
          </li>
        </ul>
      </div>
    </div>

    <LoadingBlock v-if="loading" text="Consultando reportes..." />

    <EmptyState
      v-else-if="applyError"
      class="mt-3"
      title="No se pudieron cargar los reportes"
      :description="reportsError"
    >
      <template v-if="reportsErrorRetryable" #action>
        <button
          type="button"
          class="btn btn-sm btn-primary mt-2"
          :disabled="loading || evolutionLoading || exporting"
          @click="retryReports"
        >
          Reintentar
        </button>
      </template>
    </EmptyState>

    <template v-else>
      <ReportKpis
        :requests="requestsSummary"
        :authorizations="authorizationsSummary"
        :deliveries="deliveriesSummary"
      />

      <EmptyState
        v-if="emptyAppliedResults"
        class="mt-3"
        title="No se encontraron pedidos"
        description="No hay pedidos registrados con los filtros seleccionados."
      >
        <template #action>
          <button type="button" class="btn btn-sm btn-outline-secondary mt-2" @click="clearFilters">
            Limpiar filtros
          </button>
        </template>
      </EmptyState>

      <template v-else-if="requestsSummary && requestsSummary.total_requested > 0">
        <ComparisonChart
          v-if="requestsSummary && authorizationsSummary && deliveriesSummary"
          :requests="requestsSummary"
          :authorizations="authorizationsSummary"
          :deliveries="deliveriesSummary"
        />

        <ReportTable
          v-if="requestsSummary && authorizationsSummary && deliveriesSummary"
          title="Resumen comparativo"
          :columns="comparisonColumns"
          :rows="comparisonRows"
        />

        <ReportTable
          v-if="requestsSummary"
          title="Pedidos por tipo de comida"
          :columns="mealColumns"
          :rows="mealRows"
        />

        <ReportTable
          v-if="authorizationsSummary"
          title="Autorizaciones por tipo de comida"
          :columns="authorizationColumns"
          :rows="authorizationRows"
        />

        <ReportTable
          v-if="deliveriesSummary"
          title="Entregas por tipo de comida"
          :columns="deliveryColumns"
          :rows="deliveryRows"
        />

        <SectorChart v-if="sectorSummary?.groups?.length" :groups="sectorSummary.groups" />
        <ReportTable
          v-if="sectorSummary"
          title="Pedidos por sector"
          :columns="sectorColumns"
          :rows="sectorRows"
        />

        <MenuChart
          v-if="requestsSummary && Object.keys(requestsSummary.by_menu || {}).length > 0"
          :by-menu="requestsSummary.by_menu"
        />

        <ReportTable
          v-if="requestsSummary"
          title="Pedidos por tipo de menú"
          :columns="menuColumns"
          :rows="menuRows"
        />

        <div class="mt-3 mb-2">
          <label for="evolution-grouping" class="form-label small fw-semibold">
            Agrupar evolución por:
          </label>

          <select
            id="evolution-grouping"
            v-model="evolutionGrouping"
            class="form-select"
            :disabled="evolutionLoading || loading"
            @change="loadEvolution"
          >
            <option value="dia">Día</option>
            <option value="semana">Semana</option>
            <option value="mes">Mes</option>
          </select>
        </div>

        <LoadingBlock v-if="evolutionLoading" text="Consultando evolución..." />

        <EmptyState
          v-else-if="evolutionError"
          class="mt-3"
          title="No se pudo cargar la evolución"
          :description="reportsError"
        >
          <template v-if="reportsErrorRetryable" #action>
            <button
              type="button"
              class="btn btn-sm btn-primary mt-2"
              :disabled="loading || evolutionLoading || exporting"
              @click="retryReports"
            >
              Reintentar
            </button>
          </template>
        </EmptyState>

        <template v-else>
          <EvolutionChart
            v-if="evolutionSummary?.groups?.length"
            :groups="evolutionSummary.groups"
            :grouping="evolutionGrouping"
          />

          <ReportTable
            title="Pedidos por período"
            :columns="evolutionColumns"
            :rows="evolutionRows"
          />
        </template>
      </template>
    </template>
  </section>
</template>
