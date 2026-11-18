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

    <p v-else-if="rows.length === 0">No hay datos para los filtros seleccionados.</p>

    <div v-else class="table-responsive">
      <table class="table table-sm table-hover align-middle mb-0">
        <caption class="visually-hidden">
          {{
            title
          }}
        </caption>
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
