<script setup>
import AppIcon from '../ui/AppIcon.vue';

defineProps({
  quotas: {
    type: Array,
    required: true,
  },
  mealNames: {
    type: Object,
    default: () => ({}),
  },
  sectorNames: {
    type: Object,
    default: () => ({}),
  },
});

const emit = defineEmits(['edit', 'delete']);
</script>

<template>
  <div class="card border-0 shadow-sm mb-4">
    <div class="table-responsive">
      <table class="table table-hover align-middle mb-0">
        <thead class="border-bottom">
          <tr class="small text-secondary text-uppercase" style="letter-spacing: 0.5px">
            <th scope="col">Sector</th>
            <th scope="col">Tipo de Comida</th>
            <th scope="col" class="text-center" style="width: 200px">Cupo Regular</th>
            <th scope="col" class="text-end" style="width: 140px">Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="q in quotas" :key="q.id">
            <td>
              <span class="fw-bold">{{
                q.sector_name || sectorNames[q.sector_id] || 'Sector sin nombre'
              }}</span>
            </td>
            <td>
              <span class="badge badge-meal">
                {{ mealNames[q.meal_type_id] || 'Comida' }}
              </span>
            </td>
            <td class="text-center">
              <span class="badge badge-neutral font-monospace px-2 py-1 fs-6">
                {{ q.amount }} viandas
              </span>
            </td>
            <td class="text-end">
              <div class="btn-group btn-group-sm">
                <!-- Botón Modificar con Tooltip de Bootstrap -->
                <button
                  v-tooltip="'Modificar cupo'"
                  type="button"
                  class="btn btn-outline-primary"
                  aria-label="Modificar cupo"
                  @click="emit('edit', q)"
                >
                  <AppIcon name="pencil" :size="13" />
                </button>
                <!-- Botón Eliminar con Tooltip de Bootstrap -->
                <button
                  v-tooltip="'Eliminar cupo'"
                  type="button"
                  class="btn btn-outline-danger"
                  aria-label="Eliminar cupo"
                  @click="emit('delete', q)"
                >
                  <AppIcon name="trash" :size="13" />
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
