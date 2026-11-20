// Adaptadores de payloads de resúmenes → filas de tabla del módulo reportes.
import { formatPeriodKey } from './dates.js';

/** Mapa etiqueta→cantidad a filas de tabla. */
export function mapCountRows(data, labelKey) {
  return Object.entries(data || {}).map(([label, requested]) => ({
    [labelKey]: label,
    requested,
  }));
}

/** Mapa por comida a filas planas. */
export function mapDetailRows(data, fields) {
  return Object.entries(data || {}).map(([meal, values]) => ({
    meal,
    ...Object.fromEntries(fields.map((field) => [field, values[field]])),
  }));
}

/** Grupos del overview a filas con totales y desglose. */
export function mapGroupRows(groups = [], labelKey, formatLabel = (key) => key) {
  return groups.map((group) => ({
    [labelKey]: formatLabel(group.key),
    requested: group.requested,
    regular: group.regular,
    exception: group.exception,
    resident_lunches: group.resident_lunches,
  }));
}

/** Evolución temporal; formatea la clave según día/semana/mes. */
export function mapEvolutionRows(groups = [], grouping = 'dia') {
  return mapGroupRows(groups, 'date', (key) => formatPeriodKey(key, grouping));
}
