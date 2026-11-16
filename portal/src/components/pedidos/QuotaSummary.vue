<!-- Panel de resumen de cupos y totales por comida en tiempo real -->
<script setup>
defineProps({
  mealHours: {
    type: Array,
    default: () => [
      { id: 1, name: 'Desayuno' },
      { id: 2, name: 'Almuerzo' },
      { id: 3, name: 'Merienda' },
      { id: 4, name: 'Cena' },
    ],
  },
  estimates: {
    type: Object,
    default: () => ({}),
  },
  menuCounts: {
    type: Object,
    default: () => ({}),
  },
});
</script>

<template>
  <div class="card mb-3 shadow-sm">
    <div class="card-body p-3">
      <div class="d-flex justify-content-between align-items-center mb-2">
        <h6 class="card-title mb-0 fw-bold">Cupos y Estimación de Viandas</h6>
        <span class="badge badge-neutral">
          La condición definitiva la confirma el sistema al guardar
        </span>
      </div>

      <div class="row g-2">
        <div v-for="m in mealHours" :key="m.id" class="col-md-3 col-6">
          <div class="p-2 rounded border" style="background: var(--surface)">
            <div class="fw-semibold text-truncate small mb-1">{{ m.name }}</div>
            <div class="d-flex align-items-baseline justify-content-between">
              <span class="fs-5 fw-bold text-primary">
                {{ estimates[m.id]?.total || 0 }}
              </span>
              <span class="small text-muted"> / cupo: {{ estimates[m.id]?.quota ?? '-' }} </span>
            </div>
            <div class="d-flex gap-1 mt-1 small">
              <span class="badge badge-status-regular">
                {{ estimates[m.id]?.regulars?.size || 0 }} Regulares
              </span>
              <span
                v-if="estimates[m.id]?.exceptions?.size > 0"
                class="badge badge-status-exception"
              >
                {{ estimates[m.id]?.exceptions?.size }} Excep.
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Totales en vivo por tipo de menú -->
      <div class="mt-3 pt-2 border-top d-flex flex-wrap align-items-center gap-2">
        <span class="text-muted small fw-semibold">Viandas por tipo de menú:</span>
        <template v-if="Object.keys(menuCounts).length > 0">
          <span
            v-for="(count, menuName) in menuCounts"
            :key="menuName"
            class="badge badge-meal py-1 px-2"
          >
            {{ menuName }}: <strong>{{ count }}</strong>
          </span>
        </template>
        <span v-else class="text-muted small fst-italic">
          (Aún no hay viandas seleccionadas)
        </span>
      </div>
    </div>
  </div>
</template>
