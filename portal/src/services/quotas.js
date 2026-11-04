// Servicio para consultar los cupos asignados al sector del Jefe.

import { apiRequest } from './api.js';

/**
 * Obtiene los cupos del sector del Jefe autenticado.
 * La API ya filtra automáticamente por el sector del actor.
 */
export async function getSectorQuotas() {
  return await apiRequest('/api/quotas');
}

/**
 * Consulta el catálogo de tipos de menú predefinidos.
 */
export async function getMenuTypes() {
  return await apiRequest('/api/menu-types');
}
