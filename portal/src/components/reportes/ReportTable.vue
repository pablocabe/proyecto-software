
<script setup>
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
</script>

<template>
  <section class="card report-table">
    <h2>{{ title }}</h2>

    <p v-if="loading">Cargando datos...</p>

    <p v-else-if="rows.length === 0">
      No hay datos para los filtros seleccionados.
    </p>

    <div v-else class="table-container">
      <table>
        <thead>
          <tr>
            <th v-for="column in columns" :key="column.key" scope="col">
              {{ column.label }}
            </th>
          </tr>
        </thead>

        <tbody>
          <tr v-for="(row, index) in rows" :key="index">
            <td v-for="column in columns" :key="column.key">
              {{ row[column.key] ?? '—' }}
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<style scoped>
.report-table {
  padding: 1rem;
  margin-top: 1rem;
}

.report-table h2 {
  font-size: 1.1rem;
  margin-bottom: 1rem;
}

.table-container {
  width: 100%;
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
  text-align: left;
}

th,
td {
  padding: 0.75rem;
  border-bottom: 1px solid var(--border-color, #444);
}

th {
  font-weight: 600;
}
</style>
