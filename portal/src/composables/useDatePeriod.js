import { ref, computed } from 'vue';
import { addDays, getTodayApiDate, toDisplayDate } from '../utils/dates.js';

function weekStart(dateStr) {
  const [year, month, day] = dateStr.split('-').map(Number);
  const weekday = new Date(Date.UTC(year, month - 1, day)).getUTCDay();
  const diffToMonday = weekday === 0 ? -6 : 1 - weekday;
  return addDays(dateStr, diffToMonday);
}

/**
 * Navegación diaria y semanal. El hoy sale del reloj de Argentina.
 * @param {string} [initialMode='day']
 */
export function useDatePeriod(initialMode = 'day') {
  const viewMode = ref(initialMode);
  const currentDate = ref(getTodayApiDate());
  const startDate = ref(currentDate.value);
  const endDate = ref(currentDate.value);

  function syncDateRange() {
    if (viewMode.value === 'day') {
      startDate.value = currentDate.value;
      endDate.value = currentDate.value;
      return;
    }
    startDate.value = weekStart(currentDate.value);
    endDate.value = addDays(startDate.value, 6);
  }

  function setViewMode(mode) {
    if (viewMode.value === mode) return;
    viewMode.value = mode;
    syncDateRange();
  }

  function navigatePeriod(step) {
    const days = viewMode.value === 'day' ? step : step * 7;
    currentDate.value = addDays(currentDate.value, days);
    syncDateRange();
  }

  function goToToday() {
    currentDate.value = getTodayApiDate();
    syncDateRange();
  }

  function setSingleDate(dateStr) {
    viewMode.value = 'day';
    currentDate.value = dateStr;
    startDate.value = dateStr;
    endDate.value = dateStr;
  }

  function setRange(newStart, newEnd) {
    if (newStart) {
      currentDate.value = newStart;
      startDate.value = newStart;
    }
    if (newEnd) {
      endDate.value = newEnd;
    }
  }

  const periodLabel = computed(() => {
    if (startDate.value === endDate.value) return toDisplayDate(startDate.value);
    return `${toDisplayDate(startDate.value)} al ${toDisplayDate(endDate.value)}`;
  });

  return {
    viewMode,
    startDate,
    endDate,
    periodLabel,
    setViewMode,
    navigatePeriod,
    goToToday,
    setSingleDate,
    setRange,
  };
}
