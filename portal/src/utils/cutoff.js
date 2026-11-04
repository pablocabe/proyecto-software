// Regla de corte de pedidos (enunciado § Carga de Pedidos).
// Un pedido para la fecha D puede cargarse, modificarse o eliminarse
// hasta las {order_cutoff} del día anterior (D - 1).
// A las 18:00:00 en punto el pedido SIGUE ABIERTO. Un instante después, cierra.

import { addDays, getTodayApiDate } from './dates.js';

/**
 * Parsea un string "HH:MM" a horas y minutos numéricos.
 */
function parseTime(timeStr) {
  if (!timeStr || typeof timeStr !== 'string') return { hours: 18, minutes: 0 };
  const [h, m] = timeStr.split(':').map(Number);
  return {
    hours: Number.isFinite(h) ? h : 18,
    minutes: Number.isFinite(m) ? m : 0,
  };
}

/**
 * Determina si la fecha de pedido targetDateStr sigue abierta según cutoffTimeStr.
 *
 * @param {string} targetDateStr - Fecha del pedido en formato YYYY-MM-DD.
 * @param {string} cutoffTimeStr - Horario de corte "HH:MM" (por defecto "18:00").
 * @param {Date} now - Momento actual (por defecto new Date()).
 * @returns {boolean} true si todavía se puede cargar/editar, false si ya cerró.
 */
export function isOrderDateOpen(targetDateStr, cutoffTimeStr = '18:00', now = new Date()) {
  if (!targetDateStr) return false;

  const todayStr = getTodayApiDate();
  // No se pueden cargar fechas pasadas ni pedidos para el día de hoy
  // (porque el corte del día de hoy venció ayer a las 18:00).
  if (targetDateStr <= todayStr) {
    return false;
  }

  // Límite: día anterior al pedido a la hora de corte
  const previousDayStr = addDays(targetDateStr, -1);
  const { hours, minutes } = parseTime(cutoffTimeStr);

  const [pYear, pMonth, pDay] = previousDayStr.split('-').map(Number);
  // Deadline exacto al segundo 59 para contemplar el minuto entero
  const deadline = new Date(pYear, pMonth - 1, pDay, hours, minutes, 59, 999);

  return now.getTime() <= deadline.getTime();
}

/**
 * Devuelve la primera fecha futura válida disponible para cargar pedidos.
 */
export function getFirstAvailableDate(cutoffTimeStr = '18:00', now = new Date()) {
  let candidate = addDays(getTodayApiDate(), 1);
  while (!isOrderDateOpen(candidate, cutoffTimeStr, now)) {
    candidate = addDays(candidate, 1);
  }
  return candidate;
}
