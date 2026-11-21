// Reloj del portal. El «hoy», el corte y las horas en pantalla usan
// America/Argentina/Buenos_Aires, la misma zona que la API.
// Una fecha YYYY-MM-DD de la API es un día de calendario: sumarla o
// mostrarla no pasa por la zona del navegador.

const ARGENTINA_TZ = 'America/Argentina/Buenos_Aires';

function pad(value) {
  return String(value).padStart(2, '0');
}

function ymd(year, month, day) {
  return `${year}-${pad(month)}-${pad(day)}`;
}

function argentinaParts(instant) {
  const formatted = new Intl.DateTimeFormat('en-US', {
    timeZone: ARGENTINA_TZ,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    fractionalSecondDigits: 3,
    hourCycle: 'h23',
  }).formatToParts(instant);
  const part = {};
  for (const item of formatted) {
    if (item.type !== 'literal') part[item.type] = item.value;
  }
  let hour = Number(part.hour);
  if (hour === 24) hour = 0;
  return {
    year: Number(part.year),
    month: Number(part.month),
    day: Number(part.day),
    hour,
    minute: Number(part.minute),
    second: Number(part.second),
    ms: part.fractionalSecond || '000',
  };
}

/**
 * Instante en hora de Argentina, ordenable como texto: YYYY-MM-DDTHH:MM:SS.mmm.
 */
export function argentinaDateTime(now = new Date()) {
  const parts = argentinaParts(now);
  return `${ymd(parts.year, parts.month, parts.day)}T${pad(parts.hour)}:${pad(parts.minute)}:${pad(parts.second)}.${parts.ms}`;
}

/**
 * Hoy en Argentina, YYYY-MM-DD.
 */
export function getTodayApiDate(now = new Date()) {
  return argentinaDateTime(now).slice(0, 10);
}

/**
 * Determina si una fecha YYYY-MM-DD es estrictamente anterior a hoy en Argentina.
 * @param {string|null|undefined} dateStr
 * @return {boolean}
 */
export function isPastDate(dateStr) {
  if (!dateStr) return false;
  return String(dateStr).slice(0, 10) < getTodayApiDate();
}

/**
 * Convierte YYYY-MM-DD a dd/mm/aaaa. No interpreta la cadena como instante.
 */
export function toDisplayDate(apiDateStr) {
  if (!apiDateStr) return '';
  const parts = String(apiDateStr).split('T')[0].split('-');
  if (parts.length !== 3) return apiDateStr;
  const [year, month, day] = parts;
  return `${day}/${month}/${year}`;
}

/**
 * Clave de agrupamiento de reportes a etiqueta de UI:
 * día YYYY-MM-DD → dd/mm/aaaa;
 * semana YYYY-MM-DD (lunes) → «Semana del dd/mm/aaaa»;
 * mes YYYY-MM → mm/aaaa.
 *
 * @param {string} key
 * @param {'dia'|'semana'|'mes'|null} [grouping]
 */
export function formatPeriodKey(key, grouping = null) {
  if (!key) return '';
  const value = String(key);
  if (/^\d{4}-\d{2}-\d{2}$/.test(value)) {
    const dayLabel = toDisplayDate(value);
    if (grouping === 'semana') {
      return `Semana del ${dayLabel}`;
    }
    return dayLabel;
  }
  if (/^\d{4}-\d{2}$/.test(value)) {
    const [year, month] = value.split('-');
    return `${month}/${year}`;
  }
  return value;
}

export const toDisplayPeriod = formatPeriodKey;

/**
 * Suma días a una fecha YYYY-MM-DD, en el calendario, sin zona horaria.
 */
export function addDays(apiDateStr, days) {
  const [year, month, day] = String(apiDateStr).split('-').map(Number);
  const utc = new Date(Date.UTC(year, month - 1, day));
  utc.setUTCDate(utc.getUTCDate() + days);
  return ymd(utc.getUTCFullYear(), utc.getUTCMonth() + 1, utc.getUTCDate());
}

/**
 * Fechas YYYY-MM-DD entre startDate y endDate, inclusive.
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
 * Nombre del día en español para una fecha YYYY-MM-DD.
 */
export function getDayName(apiDateStr) {
  if (!apiDateStr) return '';
  const [year, month, day] = String(apiDateStr).split('-').map(Number);
  const date = new Date(Date.UTC(year, month - 1, day));
  return date.toLocaleDateString('es-AR', { weekday: 'long', timeZone: 'UTC' });
}

/** Partes AR desde ISO, o null si vacío / inválido. */
function argentinaPartsFromIso(isoStr) {
  if (!isoStr) return null;
  const instant = new Date(isoStr);
  if (Number.isNaN(instant.getTime())) return null;
  return argentinaParts(instant);
}

/**
 * Timestamp ISO a HH:MM en hora de Argentina.
 */
export function toDisplayTime(isoStr) {
  const parts = argentinaPartsFromIso(isoStr);
  if (!parts) return isoStr ? isoStr : '';
  return `${pad(parts.hour)}:${pad(parts.minute)}`;
}

/**
 * Timestamp ISO a dd/mm/aaaa HH:MM en hora de Argentina.
 */
export function toDisplayDateTime(isoStr) {
  const parts = argentinaPartsFromIso(isoStr);
  if (!parts) return isoStr ? isoStr : '';
  return `${pad(parts.day)}/${pad(parts.month)}/${parts.year} ${pad(parts.hour)}:${pad(parts.minute)}`;
}

/**
 * Calcula la fecha máxima permitida para un período a partir de una fecha de inicio.
 * - semanal: 7 días corridos inclusive (startDate + 6 días).
 * - mensual: último día del mes calendario de startDate.
 * - diaria: el mismo día.
 *
 * @param {'diaria'|'semanal'|'mensual'|string} periodicity
 * @param {string} startDateStr YYYY-MM-DD
 * @returns {string|undefined} YYYY-MM-DD
 */
export function getMaxEndDateForPeriod(periodicity, startDateStr) {
  if (!startDateStr) return undefined;
  if (periodicity === 'semanal' || periodicity === 'semana') {
    return addDays(startDateStr, 6);
  }
  if (periodicity === 'mensual' || periodicity === 'mes') {
    const [y, m] = String(startDateStr).split('-').map(Number);
    const lastDay = new Date(y, m, 0).getDate();
    return ymd(y, m, lastDay);
  }
  if (periodicity === 'diaria' || periodicity === 'dia') {
    return startDateStr;
  }
  return undefined;
}

/**
 * Valida si un rango de fechas encaja con la periodicidad declarada
 * (equivalente en el cliente de period_range_is_valid de dates.py).
 *
 * @param {'diaria'|'semanal'|'mensual'|string} periodicity
 * @param {string} startDateStr YYYY-MM-DD
 * @param {string} endDateStr YYYY-MM-DD
 * @returns {boolean}
 */
export function isPeriodRangeValid(periodicity, startDateStr, endDateStr) {
  if (!startDateStr || !endDateStr || startDateStr > endDateStr) return false;
  if (periodicity === 'diaria') {
    return startDateStr === endDateStr;
  }
  if (periodicity === 'semanal') {
    return endDateStr <= addDays(startDateStr, 6);
  }
  if (periodicity === 'mensual') {
    const [y1, m1] = String(startDateStr).split('-').slice(0, 2);
    const [y2, m2] = String(endDateStr).split('-').slice(0, 2);
    return y1 === y2 && m1 === m2;
  }
  return false;
}
