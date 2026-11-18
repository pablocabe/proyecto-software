// Comida en curso según meal_hours (start/end) de GET /api/configuration.
// Zona: America/Argentina/Buenos_Aires (igual que el corte).

import { argentinaDateTime } from './dates.js';

/** Respaldo si GET /api/configuration todavía no trajo meal_hours. */
export const DEFAULT_MEAL_HOURS = [
  { id: 1, name: 'Desayuno' },
  { id: 2, name: 'Almuerzo' },
  { id: 3, name: 'Merienda' },
  { id: 4, name: 'Cena' },
];

/**
 * @param {Array<{id: number, name: string}>|null|undefined} mealHours
 * @returns {Array<{id: number, name: string}>}
 */
export function resolveMealHours(mealHours) {
  return Array.isArray(mealHours) && mealHours.length > 0 ? mealHours : DEFAULT_MEAL_HOURS;
}

/**
 * Determina si un tipo de comida (objeto `{ id, name }` o ID numérico) corresponde a Almuerzo.
 * @param {Object|number|string|null|undefined} mealOrId
 * @return {boolean}
 */
export function isLunchMeal(mealOrId) {
  if (mealOrId == null) return false;
  if (typeof mealOrId === 'object') {
    return (mealOrId.name || '').toLowerCase() === 'almuerzo' || Number(mealOrId.id) === 2;
  }
  return Number(mealOrId) === 2 || String(mealOrId).toLowerCase() === 'almuerzo';
}

/**
 * Comida en curso según la hora de Argentina.
 * Ventana [start, end] en HH:MM. Si ninguna aplica, null.
 *
 * @param {Array<{id: number, name: string, start: string, end: string}>|null|undefined} mealHours
 * @param {Date} [now]
 * @returns {object|null}
 */
export function getCurrentMeal(mealHours, now = new Date()) {
  if (!Array.isArray(mealHours) || mealHours.length === 0) return null;

  const current = argentinaDateTime(now).slice(11, 16);

  for (const meal of mealHours) {
    const start = typeof meal.start === 'string' ? meal.start.slice(0, 5) : '';
    const end = typeof meal.end === 'string' ? meal.end.slice(0, 5) : '';
    if (!start || !end) continue;
    if (current >= start && current <= end) return meal;
  }

  return null;
}
