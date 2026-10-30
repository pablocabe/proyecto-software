// Parámetros de GET /api/configuration. No pide token.
// Mantenimiento, horarios de comida, corte y página salen de acá.

import { defineStore } from 'pinia';
import { ref } from 'vue';

import { apiRequest } from '../services/api.js';

export const useConfigurationStore = defineStore('configuration', () => {
  const configuration = ref(null);

  async function load() {
    configuration.value = await apiRequest('/api/configuration');
    return configuration.value;
  }

  return { configuration, load };
});
