// Un pedido para la fecha D sigue abierto hasta las {order_cutoff} del día
// anterior, en America/Argentina/Buenos_Aires. A las 18:00:00.000 en punto
// sigue abierto. El instante siguiente ya cierra.

import { addDays, argentinaDateTime, getTodayApiDate } from './dates.js';

function cutoffClock(timeStr) {
  const [rawHours, rawMinutes] = String(timeStr || '18:00').split(':');
  const hours = Number(rawHours);
  const minutes = Number(rawMinutes);
  const h = Number.isFinite(hours) ? hours : 18;
  const m = Number.isFinite(minutes) ? minutes : 0;
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
}

/**
 * true si targetDateStr todavía se puede cargar, editar o borrar.
 */
export function isOrderDateOpen(targetDateStr, cutoffTimeStr = '18:00', now = new Date()) {
  if (!targetDateStr) return false;
  const deadline = `${addDays(targetDateStr, -1)}T${cutoffClock(cutoffTimeStr)}:00.000`;
  return argentinaDateTime(now) <= deadline;
}

/**
 * Primera fecha futura que todavía no venció el corte.
 */
export function getFirstAvailableDate(cutoffTimeStr = '18:00', now = new Date()) {
  const tomorrow = addDays(getTodayApiDate(now), 1);
  return isOrderDateOpen(tomorrow, cutoffTimeStr, now) ? tomorrow : addDays(tomorrow, 1);
}
