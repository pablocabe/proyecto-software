<script setup>
import { computed, onMounted, ref } from 'vue';
import { useConfigurationStore } from '@/stores/configuration';
import { useKioskStore } from '@/stores/kiosk';

const configuration = useConfigurationStore();
const kioskStore = useKioskStore();
const isOpen = ref(false);

const fallbackMeals = [
  { id: 1, name: 'Desayuno', start: '06:00', end: '10:00' },
  { id: 2, name: 'Almuerzo', start: '11:00', end: '14:00' },
  { id: 3, name: 'Merienda', start: '15:00', end: '18:00' },
  { id: 4, name: 'Cena', start: '19:00', end: '23:59' },
];

const meals = computed(() => configuration.configuration?.meal_hours || fallbackMeals);

function currentMeal() {
  const now = new Date();
  const current = `${String(now.getHours()).padStart(2, '0')}:${String(now.getMinutes()).padStart(
    2,
    '0',
  )}`;
  return meals.value.find(
    (meal) => current >= meal.start.slice(0, 5) && current <= meal.end.slice(0, 5),
  );
}

const selectedMeal = computed(() => {
  if (kioskStore.manualMealOverride) {
    return meals.value.find((meal) => meal.id === kioskStore.mealInProgressId);
  }
  return currentMeal() || meals.value[0];
});

function selectMeal(meal) {
  kioskStore.setMeal(meal.id);
  isOpen.value = false;
}

onMounted(() => {
  if (!kioskStore.manualMealOverride) {
    const automatic = currentMeal();
    if (automatic) kioskStore.setMeal(automatic.id, false);
  }
});
</script>

<template>
  <div
    class="bg-primary text-white p-3 d-flex justify-content-center align-items-center position-relative"
  >
    <span class="fs-4 fw-bold me-3">{{ selectedMeal?.name || 'Comida' }}</span>
    <button
      class="btn btn-sm btn-light fw-bold"
      type="button"
      style="min-width: 48px; min-height: 48px"
      @click="isOpen = !isOpen"
    >
      Cambiar
    </button>

    <div
      v-if="isOpen"
      class="position-absolute top-100 bg-white rounded shadow p-2"
      style="z-index: 20"
    >
      <button
        v-for="meal in meals"
        :key="meal.id"
        class="btn btn-outline-primary d-block w-100 mb-1 text-start"
        type="button"
        @click="selectMeal(meal)"
      >
        {{ meal.name }}
      </button>
    </div>
  </div>
</template>
