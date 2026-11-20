import { computed, nextTick, reactive, ref, watch } from 'vue';

import {
  getRequestsSummary,
  getReportsOverview,
  downloadSummaryCsv,
} from '../services/summaries.js';
import { listSectors } from '../services/sectors.js';
import { listMenuTypes } from '../services/quotas.js';
import { useFeedbackStore } from '../stores/feedback.js';
import { isRetryableApiError, messageForApiError } from '../utils/httpErrors.js';
import {
  mapCountRows,
  mapDetailRows,
  mapGroupRows,
  mapEvolutionRows,
} from '../utils/reportTableMappers.js';

export function useReportesQuery() {
  const feedback = useFeedbackStore();

  const loading = ref(false);
  const exporting = ref(false);

  const filters = reactive({
    startDate: '',
    endDate: '',
    sectorId: '',
    mealTypeId: '',
    menuTypeId: '',
    condition: '',
    status: '',
  });

  /** Último «Aplicar» exitoso; export y evolución usan esto, no el form vivo. */
  const appliedFilters = ref(null);

  const hasActiveFilters = computed(() => Object.values(filters).some((v) => Boolean(v)));
  const hasAppliedFilters = computed(() => appliedFilters.value !== null);

  const dateErrors = reactive({
    startDate: '',
    endDate: '',
  });

  const sectors = ref([]);
  const menuTypes = ref([]);
  const catalogsLoading = ref(false);
  const catalogsError = ref('');
  const catalogsErrorRetryable = ref(false);

  const requestsSummary = ref(null);
  const authorizationsSummary = ref(null);
  const deliveriesSummary = ref(null);
  const sectorSummary = ref(null);
  const evolutionSummary = ref(null);
  const evolutionGrouping = ref('dia');
  const evolutionLoading = ref(false);
  const reportsError = ref('');
  const reportsErrorRetryable = ref(false);

  const applyError = computed(() => Boolean(reportsError.value && !appliedFilters.value));
  const evolutionError = computed(() =>
    Boolean(reportsError.value && appliedFilters.value && !evolutionSummary.value),
  );
  const emptyAppliedResults = computed(
    () =>
      Boolean(appliedFilters.value) &&
      !loading.value &&
      !reportsError.value &&
      Boolean(requestsSummary.value) &&
      requestsSummary.value.total_requested === 0,
  );

  function clearReportsError() {
    reportsError.value = '';
    reportsErrorRetryable.value = false;
  }

  function setReportsError(error, fallback) {
    reportsError.value = messageForApiError(error, fallback);
    reportsErrorRetryable.value = isRetryableApiError(error);
  }

  let applyReqSeq = 0;
  let evolutionReqSeq = 0;

  function invalidatePendingReports() {
    applyReqSeq += 1;
    evolutionReqSeq += 1;
    loading.value = false;
    evolutionLoading.value = false;
  }

  function clearSummaries() {
    requestsSummary.value = null;
    authorizationsSummary.value = null;
    deliveriesSummary.value = null;
    sectorSummary.value = null;
    evolutionSummary.value = null;
  }

  function clearDateErrors() {
    dateErrors.startDate = '';
    dateErrors.endDate = '';
  }

  watch(
    () => [filters.startDate, filters.endDate],
    () => {
      clearDateErrors();
    },
  );

  function validateDateRange() {
    clearDateErrors();

    if (!filters.startDate) {
      dateErrors.startDate = 'Seleccioná la fecha desde.';
    }
    if (!filters.endDate) {
      dateErrors.endDate = 'Seleccioná la fecha hasta.';
    }
    if (filters.startDate && filters.endDate && filters.startDate > filters.endDate) {
      dateErrors.endDate = 'La fecha desde no puede ser posterior a la fecha hasta.';
    }

    if (filters.startDate && filters.endDate && !dateErrors.endDate) {
      const start = Date.parse(`${filters.startDate}T00:00:00Z`);
      const end = Date.parse(`${filters.endDate}T00:00:00Z`);
      const days = (end - start) / (24 * 60 * 60 * 1000) + 1;

      if (days > 366) {
        dateErrors.endDate = 'El rango de fechas no puede superar los 366 días.';
      }
    }

    return !dateErrors.startDate && !dateErrors.endDate;
  }

  function focusFirstDateError() {
    nextTick(() => {
      if (dateErrors.startDate) {
        document.getElementById('reportStartDate')?.focus();
        return;
      }
      if (dateErrors.endDate) {
        document.getElementById('reportEndDate')?.focus();
      }
    });
  }

  function snapshotFilters(source) {
    return {
      startDate: source.startDate,
      endDate: source.endDate,
      sectorId: source.sectorId,
      mealTypeId: source.mealTypeId,
      menuTypeId: source.menuTypeId,
      condition: source.condition,
      status: source.status,
    };
  }

  function buildFilterParams(source, extra = {}) {
    return {
      start_date: source.startDate,
      end_date: source.endDate,
      sector_id: source.sectorId,
      meal_type_id: source.mealTypeId,
      menu_type_id: source.menuTypeId,
      condition: source.condition,
      status: source.status,
      ...extra,
    };
  }

  async function applyFilters() {
    clearReportsError();

    if (!validateDateRange()) {
      focusFirstDateError();
      return;
    }

    const seq = ++applyReqSeq;
    evolutionReqSeq += 1;
    evolutionLoading.value = false;
    loading.value = true;
    clearSummaries();
    const params = buildFilterParams(filters);

    try {
      const overview = await getReportsOverview({
        ...params,
        agrupamiento: evolutionGrouping.value,
      });

      if (seq !== applyReqSeq) return;

      requestsSummary.value = overview.requests;
      authorizationsSummary.value = overview.authorizations;
      deliveriesSummary.value = overview.deliveries;
      sectorSummary.value = overview.by_sector;
      evolutionSummary.value = overview.evolution;
      appliedFilters.value = snapshotFilters(filters);
    } catch (error) {
      if (seq !== applyReqSeq) return;
      clearSummaries();
      appliedFilters.value = null;
      const msg = messageForApiError(error, 'No se pudieron cargar los reportes.');
      if (isRetryableApiError(error)) {
        setReportsError(error, 'No se pudieron cargar los reportes.');
      } else {
        clearReportsError();
        feedback.error(msg);
      }
    } finally {
      if (seq === applyReqSeq) {
        loading.value = false;
      }
    }
  }

  async function loadEvolution() {
    if (!appliedFilters.value || loading.value) return;

    const seq = ++evolutionReqSeq;
    evolutionLoading.value = true;
    clearReportsError();
    try {
      const evolutionReport = await getRequestsSummary(
        buildFilterParams(appliedFilters.value, { agrupamiento: evolutionGrouping.value }),
      );
      if (seq !== evolutionReqSeq) return;
      evolutionSummary.value = evolutionReport;
    } catch (error) {
      if (seq !== evolutionReqSeq) return;
      evolutionSummary.value = null;
      const msg = messageForApiError(error, 'No se pudo cargar la evolución de pedidos.');
      if (isRetryableApiError(error)) {
        setReportsError(error, 'No se pudo cargar la evolución de pedidos.');
      } else {
        clearReportsError();
        feedback.error(msg);
      }
    } finally {
      if (seq === evolutionReqSeq) {
        evolutionLoading.value = false;
      }
    }
  }

  async function exportReport(type) {
    if (!appliedFilters.value) {
      feedback.error('Aplicá los filtros antes de exportar el CSV.');
      return;
    }

    exporting.value = true;

    try {
      await downloadSummaryCsv(type, buildFilterParams(appliedFilters.value));
      feedback.success('Reporte CSV descargado con éxito.');
    } catch (error) {
      feedback.error(messageForApiError(error, 'No se pudo exportar el reporte.'));
    } finally {
      exporting.value = false;
    }
  }

  function clearFilters() {
    invalidatePendingReports();
    Object.keys(filters).forEach((key) => {
      filters[key] = '';
    });
    clearSummaries();
    appliedFilters.value = null;
    clearDateErrors();
    clearReportsError();
    evolutionGrouping.value = 'dia';
  }

  function retryReports() {
    if (applyError.value) {
      applyFilters();
    } else if (evolutionError.value) {
      loadEvolution();
    }
  }

  async function loadCatalogs() {
    catalogsLoading.value = true;
    catalogsError.value = '';
    catalogsErrorRetryable.value = false;

    try {
      const [sectorsResult, menusResult] = await Promise.allSettled([
        listSectors({ status: 'todos' }),
        listMenuTypes(),
      ]);

      sectors.value = sectorsResult.status === 'fulfilled' ? sectorsResult.value : [];
      menuTypes.value = menusResult.status === 'fulfilled' ? menusResult.value : [];

      const failed = [];

      if (sectorsResult.status === 'rejected') {
        failed.push({ name: 'sectores', error: sectorsResult.reason });
      }

      if (menusResult.status === 'rejected') {
        failed.push({ name: 'tipos de menú', error: menusResult.reason });
      }

      if (failed.length === 0) return;

      const message = `No se pudieron cargar: ${failed.map((item) => item.name).join(' y ')}.`;
      const retryable = failed.some((item) => isRetryableApiError(item.error));

      if (retryable) {
        catalogsError.value = message;
        catalogsErrorRetryable.value = true;
      } else {
        feedback.error(message);
      }
    } finally {
      catalogsLoading.value = false;
    }
  }

  // Columnas y filas calculadas para tablas
  const comparisonColumns = [
    { key: 'concept', label: 'Concepto' },
    { key: 'quantity', label: 'Cantidad' },
  ];

  const comparisonRows = computed(() => [
    {
      concept: 'Pedidas',
      quantity: requestsSummary.value?.total_requested ?? 0,
    },
    {
      concept: 'Autorizadas',
      quantity: authorizationsSummary.value?.total_authorized ?? 0,
    },
    {
      concept: 'Entregadas',
      quantity: deliveriesSummary.value?.total_delivered ?? 0,
    },
  ]);

  const mealColumns = [
    { key: 'meal', label: 'Comida' },
    { key: 'requested', label: 'Pedidas' },
  ];

  const mealRows = computed(() => mapCountRows(requestsSummary.value?.by_meal, 'meal'));

  const menuColumns = [
    { key: 'menu', label: 'Tipo de menú' },
    { key: 'requested', label: 'Pedidas' },
  ];

  const menuRows = computed(() => mapCountRows(requestsSummary.value?.by_menu, 'menu'));

  const authorizationColumns = [
    { key: 'meal', label: 'Comida' },
    { key: 'requested', label: 'Pedidas' },
    { key: 'authorized', label: 'Autorizadas' },
    { key: 'difference', label: 'Diferencia' },
  ];

  const authorizationRows = computed(() =>
    mapDetailRows(authorizationsSummary.value?.by_meal, ['requested', 'authorized', 'difference']),
  );

  const deliveryColumns = [
    { key: 'meal', label: 'Comida' },
    { key: 'authorized', label: 'Autorizadas' },
    { key: 'delivered', label: 'Entregadas' },
    { key: 'difference', label: 'Diferencia' },
  ];

  const deliveryRows = computed(() =>
    mapDetailRows(deliveriesSummary.value?.by_meal, ['authorized', 'delivered', 'difference']),
  );

  const sectorColumns = [
    { key: 'sector', label: 'Sector' },
    { key: 'requested', label: 'Pedidas' },
    { key: 'regular', label: 'Regulares' },
    { key: 'exception', label: 'Excepciones' },
    { key: 'resident_lunches', label: 'Almuerzos residentes' },
  ];

  const sectorRows = computed(() => mapGroupRows(sectorSummary.value?.groups, 'sector'));

  const evolutionColumns = [
    { key: 'date', label: 'Período' },
    { key: 'requested', label: 'Pedidas' },
    { key: 'regular', label: 'Regulares' },
    { key: 'exception', label: 'Excepciones' },
    { key: 'resident_lunches', label: 'Almuerzos residentes' },
  ];

  const evolutionRows = computed(() =>
    mapEvolutionRows(evolutionSummary.value?.groups, evolutionGrouping.value),
  );

  return {
    filters,
    appliedFilters,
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
  };
}
