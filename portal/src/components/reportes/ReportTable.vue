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
  <section class="card border-0 shadow-sm mt-3">
    <div class="card-body p-3">
      <h2 class="h6 fw-bold mb-3">{{ title }}</h2>

      <p v-if="loading" class="text-muted small mb-0">Cargando datos...</p>

      <p v-else-if="rows.length === 0" class="text-muted small mb-0">
        No hay datos para los filtros seleccionados.
      </p>

    <div v-else class="table-responsive">
      <table class="table table-sm mb-0">
        <caption class="visually-hidden">
          {{ title }}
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
    </div>
  </section>
</template>

<style scoped>
.report-table {
  padding: 1rem;
  margin-top: 1rem;
  min-width: 0;
}

.report-table h2 {
  font-size: 1.1rem;
  margin-bottom: 1rem;
}

.report-table :deep(th),
.report-table :deep(td) {
  border-bottom-color: var(--bs-border-color);
}
</style>
