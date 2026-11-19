// Parámetros de GET /api/configuration. No pide token.
// orderCutoff, mealHours e itemsPerPage se publican para las pantallas.
// Si todavía no hay respuesta, orderCutoff usa DEFAULT_ORDER_CUTOFF (cutoff.js).

import { defineStore } from 'pinia';
import { computed, ref } from 'vue';

import { apiRequest } from '../services/api.js';
import { DEFAULT_ORDER_CUTOFF } from '../utils/cutoff.js';

const DEFAULT_ITEMS_PER_PAGE = 25;

function clockOrEmpty(value) {
  return typeof value === 'string' && value.trim() !== '' ? value.trim() : '';
}

export const useConfigurationStore = defineStore('configuration', () => {
  const configuration = ref(null);

  const orderCutoff = computed(
    () => clockOrEmpty(configuration.value?.order_cutoff) || DEFAULT_ORDER_CUTOFF,
  );

  const mealHours = computed(() => {
    const hours = configuration.value?.meal_hours;
    if (!Array.isArray(hours) || hours.length === 0) {
      return null;
    }
    return hours;
  });

  const itemsPerPage = computed(() => {
    const n = Number(configuration.value?.items_per_page);
    return Number.isFinite(n) && n > 0 ? n : DEFAULT_ITEMS_PER_PAGE;
  });

  async function load() {
    configuration.value = await apiRequest('/api/configuration');
    return configuration.value;
  }

  return { configuration, orderCutoff, mealHours, itemsPerPage, load };
});
