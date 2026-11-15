// Comida en curso según meal_hours (start/end) de GET /api/configuration.
// Zona: America/Argentina/Buenos_Aires (igual que el corte).
// Pensado para el kiosco: la UI puede sobrescribir el resultado a mano.

import { argentinaDateTime } from './dates.js';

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
