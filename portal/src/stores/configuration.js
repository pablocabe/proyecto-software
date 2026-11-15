// Parámetros de GET /api/configuration. No pide token.
// La carga y el historial leen orderCutoff y mealHours. Si todavía no hay
// respuesta, quedan vacíos y esas pantallas usan su propio valor de respaldo.

import { defineStore } from 'pinia';
import { computed, ref } from 'vue';

import { apiRequest } from '../services/api.js';

function clockOrEmpty(value) {
  return typeof value === 'string' && value.trim() !== '' ? value.trim() : '';
}

export const useConfigurationStore = defineStore('configuration', () => {
  const configuration = ref(null);

  const orderCutoff = computed(() => clockOrEmpty(configuration.value?.order_cutoff));

  const mealHours = computed(() => {
    const hours = configuration.value?.meal_hours;
    if (!Array.isArray(hours) || hours.length === 0) {
      return null;
    }
    return hours;
  });

  async function load() {
    configuration.value = await apiRequest('/api/configuration');
    return configuration.value;
  }

  return { configuration, orderCutoff, mealHours, load };
});
