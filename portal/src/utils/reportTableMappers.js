import { formatPeriodKey } from './dates.js';

export function mapCountRows(data, labelKey) {
  return Object.entries(data || {}).map(([label, requested]) => ({
    [labelKey]: label,
    requested,
  }));
}

export function mapDetailRows(data, fields) {
  return Object.entries(data || {}).map(([meal, values]) => ({
    meal,
    ...Object.fromEntries(fields.map((field) => [field, values[field]])),
  }));
}

export function mapGroupRows(groups = [], labelKey, formatLabel = (key) => key) {
  return groups.map((group) => ({
    [labelKey]: formatLabel(group.key),
    requested: group.requested,
    regular: group.regular,
    exception: group.exception,
    resident_lunches: group.resident_lunches,
  }));
}

export function mapEvolutionRows(groups = [], grouping = 'dia') {
  return mapGroupRows(groups, 'date', (key) => formatPeriodKey(key, grouping));
}
