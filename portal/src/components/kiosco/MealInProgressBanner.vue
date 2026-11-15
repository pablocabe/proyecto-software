<script setup>
import { computed, onMounted, ref, watch } from 'vue';
import { useConfigurationStore } from '@/stores/configuration';
import { useKioskStore } from '@/stores/kiosk';
import { getCurrentMeal } from '@/utils/mealHours.js';

const configuration = useConfigurationStore();
const kioskStore = useKioskStore();
const isOpen = ref(false);

const meals = computed(() => configuration.mealHours || []);

const automaticMeal = computed(() => getCurrentMeal(meals.value));

const selectedMeal = computed(() => {
  if (kioskStore.manualMealOverride) {
    return meals.value.find((meal) => meal.id === kioskStore.mealInProgressId) || null;
  }
  return automaticMeal.value;
});

function selectMeal(meal) {
  kioskStore.setMeal(meal.id, true);
  isOpen.value = false;
}

function syncAutomaticMeal() {
  if (kioskStore.manualMealOverride) return;
  const automatic = automaticMeal.value;
  if (automatic) {
    kioskStore.setMeal(automatic.id, false);
  }
}

onMounted(syncAutomaticMeal);
watch(automaticMeal, syncAutomaticMeal);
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
      :disabled="meals.length === 0"
      @click="isOpen = !isOpen"
    >
      Cambiar
    </button>

    <div
      v-if="isOpen && meals.length > 0"
      class="position-absolute top-100 bg-white rounded shadow p-2"
      style="z-index: 20"
    >
      <button
        v-for="meal in meals"
        :key="meal.id"
        class="btn btn-outline-primary d-block w-100 mb-1 text-start"
        type="button"
        style="min-height: 48px"
        @click="selectMeal(meal)"
      >
        {{ meal.name }}
      </button>
    </div>
  </div>
</template>
