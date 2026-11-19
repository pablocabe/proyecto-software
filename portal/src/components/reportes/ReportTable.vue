<script setup>
import { useId } from 'vue';

defineProps({
  title: {
    type: String,
    required: true,
  },
  columns: {
    type: Array,
    required: true,
  },
  rows: {
    type: Array,
    required: true,
  },
  loading: {
    type: Boolean,
    default: false,
  },
});

const headingId = useId();
const numberFormatter = new Intl.NumberFormat('es-AR');

function formatCell(value) {
  if (value === null || value === undefined) return '—';
  return typeof value === 'number' ? numberFormatter.format(value) : value;
}

function isNumericColumn(column) {
  return (
    column.key !== 'concept' &&
    column.key !== 'meal' &&
    column.key !== 'menu' &&
    column.key !== 'sector' &&
    column.key !== 'date'
  );
}
</script>

<template>
  <section class="card report-table">
    <h2 :id="headingId">{{ title }}</h2>

    <p v-if="loading" role="status">Cargando datos...</p>

    <p v-else-if="rows.length === 0" role="status">No hay datos para los filtros seleccionados.</p>

    <div v-else class="table-responsive">
      <table class="table table-sm table-hover align-middle mb-0" :aria-labelledby="headingId">
        <thead>
          <tr>
            <th
              v-for="column in columns"
              :key="column.key"
              scope="col"
              :class="{ 'text-end': isNumericColumn(column) }"
            >
              {{ column.label }}
            </th>
          </tr>
        </thead>

        <tbody>
          <tr v-for="(row, index) in rows" :key="index">
            <td
              v-for="column in columns"
              :key="column.key"
              :class="{ 'text-end': isNumericColumn(column) }"
            >
              {{ formatCell(row[column.key]) }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>
