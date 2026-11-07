<script setup>
defineProps({
  quotas: {
    type: Array,
    required: true,
  },
  mealNames: {
    type: Object,
    default: () => ({
      1: 'Desayuno',
      2: 'Almuerzo',
      3: 'Merienda',
      4: 'Cena',
    }),
  },
});

const emit = defineEmits(['edit', 'delete']);
</script>

<template>
  <div class="card border-0 shadow-sm mb-4">
    <div class="table-responsive">
      <table class="table table-hover align-middle mb-0">
        <thead class="table-light border-bottom">
          <tr class="small text-secondary text-uppercase" style="letter-spacing: 0.5px">
            <th scope="col" style="width: 80px">ID</th>
            <th scope="col">Sector</th>
            <th scope="col">Tipo de Comida</th>
            <th scope="col" class="text-center" style="width: 180px">Cupo Regular</th>
            <th scope="col" class="text-end" style="width: 140px">Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="q in quotas" :key="q.id">
            <td class="fw-semibold font-monospace small text-muted">#{{ q.id }}</td>
            <td>
              <span class="fw-bold text-dark">{{ q.sector_name || `Sector #${q.sector_id}` }}</span>
            </td>
            <td>
              <span class="badge bg-light text-dark border">
                {{ mealNames[q.meal_type_id] || `Comida #${q.meal_type_id}` }}
              </span>
            </td>
            <td class="text-center">
              <span class="badge bg-light text-dark border font-monospace px-2 py-1 fs-6">
                {{ q.amount }} viandas
              </span>
            </td>
            <td class="text-end">
              <div class="btn-group btn-group-sm">
                <!-- Botón Modificar con Tooltip de Bootstrap -->
                <button
                  v-tooltip="'Modificar cupo'"
                  type="button"
                  class="btn btn-outline-secondary text-dark"
                  aria-label="Modificar cupo"
                  @click="emit('edit', q)"
                >
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    width="13"
                    height="13"
                    fill="currentColor"
                    viewBox="0 0 16 16"
                  >
                    <path
                      d="M12.146.146a.5.5 0 0 1 .708 0l3 3a.5.5 0 0 1 0 .708l-10 10a.5.5 0 0 1-.168.11l-5 2a.5.5 0 0 1-.65-.65l2-5a.5.5 0 0 1 .11-.168l10-10zM11.207 2.5 13.5 4.793 14.793 3.5 12.5 1.207 11.207 2.5zm1.586 3L10.5 3.207 4 9.707V10h.5a.5.5 0 0 1 .5.5v.5h.5a.5.5 0 0 1 .5.5v.5h.293l6.5-6.5zm-9.761 5.175-.106.106-1.528 3.821 3.821-1.528.106-.106A.5.5 0 0 1 5 12.5V12h-.5a.5.5 0 0 1-.5-.5V11h-.5a.5.5 0 0 1-.468-.325z"
                    />
                  </svg>
                </button>
                <!-- Botón Eliminar con Tooltip de Bootstrap -->
                <button
                  v-tooltip="'Eliminar cupo'"
                  type="button"
                  class="btn btn-outline-danger"
                  aria-label="Eliminar cupo"
                  @click="emit('delete', q)"
                >
                  <svg
                    xmlns="http://www.w3.org/2000/svg"
                    width="13"
                    height="13"
                    fill="currentColor"
                    viewBox="0 0 16 16"
                  >
                    <path
                      d="M5.5 5.5A.5.5 0 0 1 6 6v6a.5.5 0 0 1-1 0V6a.5.5 0 0 1 .5-.5zm2.5 0a.5.5 0 0 1 .5.5v6a.5.5 0 0 1-1 0V6a.5.5 0 0 1 .5-.5zm3 .5a.5.5 0 0 0-1 0v6a.5.5 0 0 0 1 0V6z"
                    />
                    <path
                      fill-rule="evenodd"
                      d="M14.5 3a1 1 0 0 1-1 1H13v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V4h-.5a1 1 0 0 1-1-1V2a1 1 0 0 1 1-1H6a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1h3.5a1 1 0 0 1 1 1v1zM4.118 4 4 4.059V13a1 1 0 0 0 1 1h6a1 1 0 0 0 1-1V4.059L11.882 4H4.118zM2.5 3V2h11v1h-11z"
                    />
                  </svg>
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
