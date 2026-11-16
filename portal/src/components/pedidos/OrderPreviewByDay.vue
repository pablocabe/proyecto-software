<!-- Componente de vista previa detallada día por día para pedidos semanales o mensuales -->
<script setup>
import { computed } from 'vue';
import { toDisplayDate, getDayName } from '../../utils/dates.js';

const props = defineProps({
  targetDays: {
    type: Array,
    default: () => [],
  },
  selectedMeals: {
    type: Object,
    default: () => ({}),
  },
  personnelList: {
    type: Array,
    default: () => [],
  },
  mealHours: {
    type: Array,
    default: () => [],
  },
});

// Obtiene la lista de personas con sus comidas asignadas
const dinersSummary = computed(() => {
  const mealNameMap = Object.fromEntries((props.mealHours || []).map((m) => [m.id, m.name]));
  const byPerson = {};

  for (const [mealIdStr, personIds] of Object.entries(props.selectedMeals || {})) {
    const mealId = Number(mealIdStr);
    const mealName = mealNameMap[mealId] || `Comida ${mealId}`;
    for (const pId of personIds || []) {
      if (!byPerson[pId]) {
        byPerson[pId] = [];
      }
      byPerson[pId].push(mealName);
    }
  }

  const result = [];
  for (const p of props.personnelList || []) {
    const meals = byPerson[p.id];
    if (meals && meals.length > 0) {
      result.push({
        id: p.id,
        fullName: `${p.last_name}, ${p.first_name}`,
        dni: p.dni,
        menuType: p.menu_type?.name || 'General',
        mealsText: meals.join(', '),
        mealsCount: meals.length,
      });
    }
  }

  return result;
});

const totalMealsPerDay = computed(() => {
  return dinersSummary.value.reduce((acc, d) => acc + d.mealsCount, 0);
});
</script>

<template>
  <div v-if="targetDays.length > 0" class="card mb-3 shadow-sm border-0">
    <div
      class="card-header bg-body-tertiary py-2 d-flex flex-wrap justify-content-between align-items-center gap-1"
    >
      <span class="fw-bold small text-body">
        Vista previa detallada por día ({{ targetDays.length }} pedidos a registrar)
      </span>
      <span class="badge badge-neutral small">
        {{ totalMealsPerDay }} viandas/día · Total del lote: {{ totalMealsPerDay * targetDays.length }} viandas
      </span>
    </div>

    <div class="card-body p-3">
      <div v-if="dinersSummary.length === 0" class="text-muted small fst-italic">
        Seleccioná viandas en la grilla para previsualizar el detalle diario que se registrará para cada fecha.
      </div>

      <div v-else class="row g-2" style="max-height: 380px; overflow-y: auto">
        <div v-for="d in targetDays" :key="d" class="col-md-6 col-12">
          <div class="border rounded p-2 bg-body-tertiary h-100">
            <div class="d-flex justify-content-between align-items-center mb-2 pb-1 border-bottom">
              <span class="fw-bold small text-primary">
                {{ getDayName(d) }} {{ toDisplayDate(d) }}
              </span>
              <span class="badge badge-neutral small">
                {{ dinersSummary.length }} comensales
              </span>
            </div>

            <ul class="list-unstyled mb-0 small" style="line-height: 1.4">
              <li
                v-for="diner in dinersSummary"
                :key="diner.id"
                class="py-1 border-bottom d-flex justify-content-between align-items-baseline"
              >
                <div>
                  <strong>{{ diner.fullName }}</strong>
                  <span class="text-muted ms-1">({{ diner.mealsText }})</span>
                </div>
                <span class="badge badge-meal ms-2" style="font-size: 0.65rem">
                  {{ diner.menuType }}
                </span>
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
