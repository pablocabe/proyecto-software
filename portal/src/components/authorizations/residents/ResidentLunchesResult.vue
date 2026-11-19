<script setup>
import { toDisplayDate } from '../../../utils/dates.js';

defineProps({
  result: {
    type: Object,
    required: true,
  },
});
</script>

<template>
  <div>
    <div class="alert alert-success d-flex align-items-center justify-content-between mb-3">
      <div>
        <div class="fw-bold">{{ result.message || 'Proceso finalizado.' }}</div>
        <div class="small mt-1">
          Almuerzos generados y autorizados:
          <strong>{{ result.generated_count ?? 0 }}</strong> · Omitidos:
          <strong>{{ result.omitted_count ?? (result.omitted?.length || 0) }}</strong>
        </div>
      </div>
    </div>

    <div
      v-if="result.omitted && result.omitted.length > 0"
      class="card border-warning-subtle shadow-sm"
    >
      <div class="card-header bg-warning-subtle text-warning-emphasis py-2 px-3 small fw-bold">
        Detalle de residentes omitidos ({{ result.omitted.length }})
      </div>
      <div class="table-responsive" style="max-height: 260px; overflow-y: auto">
        <table class="table table-sm table-hover align-middle mb-0 small">
          <thead class="border-bottom">
            <tr class="text-secondary text-uppercase" style="font-size: 0.72rem">
              <th scope="col" class="ps-3">Residente</th>
              <th scope="col">Fecha</th>
              <th scope="col" class="pe-3">Motivo</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="(item, idx) in result.omitted"
              :key="`${item.person_id || idx}-${item.date || idx}`"
            >
              <td class="ps-3 fw-semibold">{{ item.person_name || 'Residente' }}</td>
              <td class="font-monospace">
                {{ item.date ? toDisplayDate(item.date) : '-' }}
              </td>
              <td class="pe-3 text-muted">{{ item.reason || 'Omitido' }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
