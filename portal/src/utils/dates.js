// Utilidades para manejo de fechas en el portal.
// Formato visual en pantalla: dd/mm/aaaa.
// Formato en API: YYYY-MM-DD.

/**
 * Convierte un objeto Date a formato ISO YYYY-MM-DD.
 */
export function toApiDate(date) {
  if (!date) return '';
  const d = new Date(date);
  const year = d.getFullYear();
  const month = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

/**
 * Convierte YYYY-MM-DD a formato argentino dd/mm/aaaa.
 */
export function toDisplayDate(apiDateStr) {
  if (!apiDateStr) return '';
  const parts = String(apiDateStr).split('T')[0].split('-');
  if (parts.length !== 3) return apiDateStr;
  const [year, month, day] = parts;
  return `${day}/${month}/${year}`;
}

/**
 * Obtiene la fecha de hoy en formato YYYY-MM-DD.
 */
export function getTodayApiDate() {
  return toApiDate(new Date());
}

/**
 * Suma días a una fecha en formato YYYY-MM-DD.
 */
export function addDays(apiDateStr, days) {
  const [year, month, day] = apiDateStr.split('-').map(Number);
  const date = new Date(year, month - 1, day);
  date.setDate(date.getDate() + days);
  return toApiDate(date);
}

/**
 * Genera una lista de fechas YYYY-MM-DD entre startDate y endDate (inclusive).
 */
export function getDatesInRange(startDateStr, endDateStr) {
  const dates = [];
  let current = startDateStr;
  while (current <= endDateStr) {
    dates.push(current);
    current = addDays(current, 1);
  }
  return dates;
}

/**
 * Devuelve el nombre del día de la semana en español (Lunes, Martes, etc.).
 */
export function getDayName(apiDateStr) {
  if (!apiDateStr) return '';
  const [year, month, day] = apiDateStr.split('-').map(Number);
  const date = new Date(year, month - 1, day);
  return date.toLocaleDateString('es-AR', { weekday: 'long' });
}

/**
 * Convierte un timestamp ISO a formato dd/mm/aaaa HH:MM.
 */
export function toDisplayDateTime(isoStr) {
  if (!isoStr) return '';
  const d = new Date(isoStr);
  if (isNaN(d.getTime())) return isoStr;
  const datePart = toDisplayDate(isoStr);
  const hours = String(d.getHours()).padStart(2, '0');
  const minutes = String(d.getMinutes()).padStart(2, '0');
  return `${datePart} ${hours}:${minutes}`;
}
