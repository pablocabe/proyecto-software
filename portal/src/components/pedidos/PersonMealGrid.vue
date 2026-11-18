<!-- Grilla interactiva de personas y asignación de las 4 comidas -->
<script setup>
import { DEFAULT_MEAL_HOURS } from '../../utils/mealHours.js';

const props = defineProps({
  personnelList: {
    type: Array,
    default: () => [],
  },
  mealHours: {
    type: Array,
    default: () => DEFAULT_MEAL_HOURS,
  },
  selectedMeals: {
    type: Object,
    default: () => ({}), // { [mealId]: [personId1, ...] }
  },
  estimates: {
    type: Object,
    default: () => ({}),
  },
  disabled: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits([
  'toggle-meal',
  'select-all-meal',
  'select-all-person',
  'remove-resident',
  'edit-personnel',
  'delete-personnel',
]);

function isChecked(mealId, personId) {
  const list = props.selectedMeals[mealId] || [];
  return list.includes(personId);
}

function isResident(p) {
  return p?.personnel_type?.name?.toLowerCase() === 'residente' || p?.is_resident === true;
}

function isLunchMeal(meal) {
  return meal?.name?.toLowerCase() === 'almuerzo' || Number(meal?.id) === 2;
}

function isRegular(mealId, personId) {
  return props.estimates[mealId]?.regulars?.has(personId) || false;
}

function isException(mealId, personId) {
  return props.estimates[mealId]?.exceptions?.has(personId) || false;
}

function onToggle(mealId, personId) {
  if (props.disabled) return;
  emit('toggle-meal', { mealId, personId });
}

function toggleAllForMeal(mealId) {
  if (props.disabled) return;
  emit('select-all-meal', mealId);
}

function toggleAllForPerson(personId) {
  if (props.disabled) return;
  emit('select-all-person', personId);
}
</script>

<template>
  <div class="table-responsive border rounded shadow-sm mb-3">
    <table class="table table-hover align-middle mb-0">
      <thead>
        <tr>
          <th style="min-width: 220px">Personal / Residente</th>
          <th>DNI</th>
          <th>Menú (Ficha)</th>
          <th v-for="m in mealHours" :key="m.id" class="text-center" style="min-width: 120px">
            <div>{{ m.name }}</div>
            <button
              type="button"
              class="btn btn-link btn-sm p-0 text-decoration-none small"
              :disabled="disabled"
              @click="toggleAllForMeal(m.id)"
            >
              Todos
            </button>
          </th>
          <th class="text-end" style="min-width: 100px">Acciones</th>
        </tr>
      </thead>
      <tbody>
        <tr v-if="personnelList.length === 0">
          <td colspan="7" class="text-center py-4 text-muted">
            No hay personal asignado en este sector.
          </td>
        </tr>

        <tr v-for="p in personnelList" :key="p.id">
          <td>
            <div class="fw-semibold">{{ p.last_name }}, {{ p.first_name }}</div>
            <span v-if="isResident(p)" class="badge badge-role"> Residente rotativo </span>
            <span v-else class="badge badge-neutral small"> Personal Fijo </span>
          </td>
          <td class="text-muted small">{{ p.dni }}</td>
          <td>
            <span class="badge badge-meal">
              {{ p.menu_type?.name || 'General' }}
            </span>
          </td>

          <!-- Checkboxes de las 4 comidas -->
          <td v-for="m in mealHours" :key="m.id" class="text-center">
            <div class="d-flex flex-column align-items-center">
              <label class="visually-hidden" :for="`meal-${m.id}-person-${p.id}`">
                {{ m.name }} para {{ p.last_name }}, {{ p.first_name }}
              </label>
              <input
                :id="`meal-${m.id}-person-${p.id}`"
                type="checkbox"
                class="form-check-input cursor-pointer"
                :checked="isChecked(m.id, p.id)"
                :disabled="disabled"
                :title="
                  isResident(p) && isLunchMeal(m)
                    ? 'El almuerzo de residentes suele generarlo Servicio de Alimentación'
                    : ''
                "
                @change="onToggle(m.id, p.id)"
              />
              <span v-if="isChecked(m.id, p.id)" class="mt-1" style="font-size: 0.7rem">
                <span v-if="isRegular(m.id, p.id)" class="badge badge-status-regular">Regular</span>
                <span v-else-if="isException(m.id, p.id)" class="badge badge-status-exception"
                  >Excepción</span
                >
              </span>
            </div>
          </td>

          <!-- Acciones por fila -->
          <td class="text-end text-nowrap">
            <button
              type="button"
              class="btn btn-outline-secondary btn-sm me-1"
              :title="
                isResident(p)
                  ? 'Marcar desayuno, merienda y cena (el almuerzo lo genera Alimentación)'
                  : 'Marcar todas las comidas para esta persona'
              "
              :disabled="disabled"
              @click="toggleAllForPerson(p.id)"
            >
              {{ isResident(p) ? '3 comidas' : '4 comidas' }}
            </button>
            <button
              v-if="isResident(p)"
              type="button"
              class="btn btn-outline-danger btn-sm"
              title="Quitar residente del pedido"
              aria-label="Quitar residente del pedido"
              :disabled="disabled"
              @click="$emit('remove-resident', p.id)"
            >
              &times;
            </button>
            <template v-else>
              <button
                type="button"
                class="btn btn-outline-primary btn-sm me-1"
                title="Editar ficha de personal fijo"
                :disabled="disabled"
                @click="$emit('edit-personnel', p)"
              >
                Editar
              </button>
              <button
                type="button"
                class="btn btn-outline-danger btn-sm"
                title="Dar de baja o desactivar personal"
                :disabled="disabled"
                @click="$emit('delete-personnel', p)"
              >
                Eliminar
              </button>
            </template>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.cursor-pointer {
  cursor: pointer;
  width: 1.25rem;
  height: 1.25rem;
}
</style>
