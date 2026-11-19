// Comida en curso según meal_hours (start/end) de GET /api/configuration.
// Zona: America/Argentina/Buenos_Aires (igual que el corte).

import { argentinaDateTime } from './dates.js';

/**
 * Normaliza la lista de horarios de comida provista por GET /api/configuration.
 * @param {Array<{id: number, name: string}>|null|undefined} mealHours
 * @returns {Array<{id: number, name: string}>}
 */
export function resolveMealHours(mealHours) {
  return Array.isArray(mealHours) ? mealHours : [];
}

/**
 * Determina si un tipo de comida (objeto `{ id, name }` o nombre) corresponde a Almuerzo.
 * @param {Object|string|null|undefined} meal
 * @return {boolean}
 */
export function isLunchMeal(meal) {
  if (!meal) return false;
  if (typeof meal === 'object') {
    return (meal.name || meal.type || '').trim().toLowerCase() === 'almuerzo';
  }
  return String(meal).trim().toLowerCase() === 'almuerzo';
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
