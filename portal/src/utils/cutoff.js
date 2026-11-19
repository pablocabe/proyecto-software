// Un pedido para la fecha D sigue abierto hasta las {order_cutoff} del día
// anterior, en America/Argentina/Buenos_Aires. A las HH:MM:00.000 en punto
// sigue abierto. El instante siguiente ya cierra.
//
// DEFAULT_ORDER_CUTOFF es el único respaldo del portal si /api/configuration
// aún no respondió (mismo valor que el seed del admin).

import { addDays, argentinaDateTime, getTodayApiDate } from './dates.js';

/** Respaldo único del horario de corte (HH:MM). */
export const DEFAULT_ORDER_CUTOFF = '18:00';

function cutoffClock(timeStr) {
  const [rawHours, rawMinutes] = String(timeStr || DEFAULT_ORDER_CUTOFF).split(':');
  const hours = Number(rawHours);
  const minutes = Number(rawMinutes);
  const h = Number.isFinite(hours) ? hours : 18;
  const m = Number.isFinite(minutes) ? minutes : 0;
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
}

/**
 * true si targetDateStr todavía se puede cargar, editar o borrar.
 */
export function isOrderDateOpen(
  targetDateStr,
  cutoffTimeStr = DEFAULT_ORDER_CUTOFF,
  now = new Date(),
) {
  if (!targetDateStr) return false;
  const deadline = `${addDays(targetDateStr, -1)}T${cutoffClock(cutoffTimeStr)}:00.000`;
  return argentinaDateTime(now) <= deadline;
}

/**
 * Primera fecha futura que todavía no venció el corte.
 */
export function getFirstAvailableDate(cutoffTimeStr = DEFAULT_ORDER_CUTOFF, now = new Date()) {
  const tomorrow = addDays(getTodayApiDate(now), 1);
  return isOrderDateOpen(tomorrow, cutoffTimeStr, now) ? tomorrow : addDays(tomorrow, 1);
}
