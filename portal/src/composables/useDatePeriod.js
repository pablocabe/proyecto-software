import { ref, computed } from 'vue';

/**
 * Convierte un string YYYY-MM-DD a un objeto Date local (a las 00:00:00 locales),
 * evitando desfasajes de huso horario ocasionados por el parser UTC de ISO-8601.
 * @param {string} str
 * @returns {Date}
 */
export function parseYMD(str) {
  if (!str) return new Date();
  const [y, m, d] = str.split('-').map(Number);
  return new Date(y, m - 1, d);
}

/**
 * Formatea un objeto Date en YYYY-MM-DD según la fecha local, sin conversión a UTC.
 * @param {Date} dateObj
 * @returns {string}
 */
export function formatYMD(dateObj) {
  const year = dateObj.getFullYear();
  const month = String(dateObj.getMonth() + 1).padStart(2, '0');
  const day = String(dateObj.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

/**
 * Formatea una cadena YYYY-MM-DD al formato visual dd/mm/aaaa requerido por el enunciado.
 * @param {string} dateStr
 * @returns {string}
 */
export function formatDMY(dateStr) {
  if (!dateStr || typeof dateStr !== 'string') return '';
  const parts = dateStr.slice(0, 10).split('-');
  if (parts.length !== 3) return dateStr;
  return `${parts[2]}/${parts[1]}/${parts[0]}`;
}

/**
 * Composable para gestionar la navegación de períodos temporales (vistas diaria y semanal).
 * Encapsula la matemática de semanas, días y sincronización reactiva de rangos de fechas.
 *
 * @param {string} [initialMode='day'] Modo inicial ('day' | 'week')
 * @returns {object} Estado reactivo y métodos de navegación temporal
 */
export function useDatePeriod(initialMode = 'day') {
  const todayStr = formatYMD(new Date());
  const viewMode = ref(initialMode);
  const currentDate = ref(todayStr);
  const startDate = ref(todayStr);
  const endDate = ref(todayStr);

  /**
   * Calcula el rango lunes-domingo de una fecha determinada.
   * @param {string} dateStr
   * @returns {{start: string, end: string}}
   */
  function computeWeekRange(dateStr) {
    const d = parseYMD(dateStr);
    const day = d.getDay();
    const diffToMonday = day === 0 ? -6 : 1 - day;
    const monday = new Date(d);
    monday.setDate(d.getDate() + diffToMonday);
    const sunday = new Date(monday);
    sunday.setDate(monday.getDate() + 6);

    return {
      start: formatYMD(monday),
      end: formatYMD(sunday),
    };
  }

  /**
   * Sincroniza startDate y endDate con la fecha actual y el modo de vista.
   */
  function syncDateRange() {
    if (viewMode.value === 'day') {
      startDate.value = currentDate.value;
      endDate.value = currentDate.value;
    } else {
      const range = computeWeekRange(currentDate.value);
      startDate.value = range.start;
      endDate.value = range.end;
    }
  }

  /**
   * Cambia el modo de vista (diaria / semanal) y sincroniza el rango.
   * @param {'day'|'week'} mode
   */
  function setViewMode(mode) {
    if (viewMode.value === mode) return;
    viewMode.value = mode;
    syncDateRange();
  }

  /**
   * Avanza o retrocede en el tiempo según el modo activo (+1 o -1 períodos).
   * @param {number} step
   */
  function navigatePeriod(step) {
    const d = parseYMD(currentDate.value);
    if (viewMode.value === 'day') {
      d.setDate(d.getDate() + step);
    } else {
      d.setDate(d.getDate() + step * 7);
    }
    currentDate.value = formatYMD(d);
    syncDateRange();
  }

  /**
   * Salta rápidamente al día actual.
   */
  function goToToday() {
    currentDate.value = todayStr;
    syncDateRange();
  }

  /**
   * Fija una fecha específica y sincroniza.
   * @param {string} dateStr Formato YYYY-MM-DD
   */
  function setSingleDate(dateStr) {
    currentDate.value = dateStr;
    startDate.value = dateStr;
    endDate.value = dateStr;
  }

  const periodLabel = computed(() => {
    if (startDate.value === endDate.value) {
      return formatDMY(startDate.value);
    }
    return `${formatDMY(startDate.value)} al ${formatDMY(endDate.value)}`;
  });

  return {
    todayStr,
    viewMode,
    currentDate,
    startDate,
    endDate,
    periodLabel,
    setViewMode,
    navigatePeriod,
    goToToday,
    setSingleDate,
    syncDateRange,
  };
}
