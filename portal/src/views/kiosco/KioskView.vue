<script setup>
import { computed, ref, onMounted, onUnmounted } from 'vue';
import { storeToRefs } from 'pinia';
import { useKioskStore } from '@/stores/kiosk';
import { useConfigurationStore } from '@/stores/configuration';

// Componentes modulares
import OfflineBanner from '@/components/kiosco/OfflineBanner.vue';
import MealInProgressBanner from '@/components/kiosco/MealInProgressBanner.vue';
import SearchDniPanel from '@/components/kiosco/SearchDniPanel.vue';
import SearchNamePanel from '@/components/kiosco/SearchNamePanel.vue';
import SearchSectorPanel from '@/components/kiosco/SearchSectorPanel.vue';
import MealStatusCard from '@/components/kiosco/MealStatusCard.vue';
import PickupPicker from '@/components/kiosco/PickupPicker.vue';
import PersonResultRow from '@/components/kiosco/PersonResultRow.vue';
import DeliverySummary from '@/components/kiosco/DeliverySummary.vue';
import SuccessSplash from '@/components/kiosco/SuccessSplash.vue';

const kioskStore = useKioskStore();
const configStore = useConfigurationStore();
const { step, pickup, isSubmitting, cart, currentPerson, searchResults, errorMessage } = storeToRefs(kioskStore);

const searchMode = ref('dni');
let idleTimer;

const nextStep = (newStep) => {
  kioskStore.setStep(newStep);
};

function mealStatus(vianda) {
  if (!vianda) return 'unauthorized';
  if (vianda.is_delivered) return 'delivered';
  return 'pending';
}

// Una card por comida de config (así aparecen también las no autorizadas).
const reviewCards = computed(() => {
  const hours = configStore.mealHours || [];
  const viandas = currentPerson.value?.lista_viandas || [];

  if (hours.length === 0) {
    return viandas.map((vianda) => ({
      key: vianda.request_detail_id || vianda.id,
      mealName: vianda.meal_type || 'Comida',
      status: mealStatus(vianda),
      menuType: vianda.menu_type || '',
      vianda,
    }));
  }

  return hours.map((meal) => {
    const vianda = viandas.find((v) => v.meal_type_id === meal.id) || null;
    return {
      key: meal.id,
      mealName: meal.name,
      status: mealStatus(vianda),
      menuType: vianda?.menu_type || '',
      vianda,
    };
  });
});

const isInCart = (mealName) => cart.value.some((item) => item.mealName === mealName);

const toggleCartItem = (vianda) => {
  if (!vianda) return;

  const mealName = vianda.meal_type || 'Comida';
  const index = cart.value.findIndex((item) => item.mealName === mealName);

  if (index >= 0) {
    cart.value.splice(index, 1);
    return;
  }

  const person = currentPerson.value?.personnel;
  cart.value.push({
    mealName,
    menuType: vianda.menu_type || 'General',
    personName: person ? `${person.first_name} ${person.last_name}` : 'Desconocido',
    request_detail_id: vianda.request_detail_id || vianda.authorization_id || vianda.id,
  });
};

const resetIdleTimer = () => {
  clearTimeout(idleTimer);
  idleTimer = setTimeout(() => {
    if (step.value !== 'search') kioskStore.reset();
  }, 30000);
};

onMounted(() => {
  kioskStore.startHealthPolling();
  window.addEventListener('click', resetIdleTimer);
  window.addEventListener('touchstart', resetIdleTimer);
  resetIdleTimer();
});

onUnmounted(() => {
  window.removeEventListener('click', resetIdleTimer);
  window.removeEventListener('touchstart', resetIdleTimer);
  clearTimeout(idleTimer);
  kioskStore.stopHealthPolling();
});
</script>

<template>
  <div class="d-flex flex-column h-100">
    <OfflineBanner />
    <MealInProgressBanner />

    <div v-if="errorMessage" class="position-absolute top-0 start-50 translate-middle-x mt-3" style="z-index: 1060; width: 90%; max-width: 500px;">
      <div class="alert alert-danger shadow-lg d-flex align-items-center fs-5 fw-bold" role="alert" style="animation: fadeInDown 0.3s ease-out;">
        <span class="me-3 fs-3">⛔</span>
        {{ errorMessage }}
      </div>
    </div>

    <div class="flex-grow-1 p-4 d-flex flex-column align-items-center justify-content-center">

      <!-- PASO 1: BUSCAR -->
      <div v-if="step === 'search'" class="text-center w-100">
        <h1 class="display-6 mb-4 fw-bold">Buscar Persona</h1>
        <div class="d-flex justify-content-center mb-4">
          <div class="btn-group shadow-sm" role="group" style="min-width: 400px;">
            <input type="radio" class="btn-check" name="searchMode" id="modeDni" value="dni" v-model="searchMode">
            <label class="btn btn-outline-primary p-3 fw-bold fs-5" for="modeDni">Por DNI</label>

            <input type="radio" class="btn-check" name="searchMode" id="modeName" value="name" v-model="searchMode">
            <label class="btn btn-outline-primary p-3 fw-bold fs-5" for="modeName">Por Nombre</label>

            <input type="radio" class="btn-check" name="searchMode" id="modeSector" value="sector" v-model="searchMode">
            <label class="btn btn-outline-primary p-3 fw-bold fs-5" for="modeSector">Por Sector</label>
          </div>
        </div>
        <SearchDniPanel v-if="searchMode === 'dni'" />
        <SearchNamePanel v-else-if="searchMode === 'name'" />
        <SearchSectorPanel v-else-if="searchMode === 'sector'" />
      </div>

      <!-- PASO 1.5: RESULTADOS -->
      <div v-else-if="step === 'results'" class="text-center w-100" style="max-width: 600px; margin: 0 auto;">
        <h1 class="display-6 mb-4">Seleccionar Persona</h1>
        <div class="list-group text-start shadow-sm mb-4">
          <PersonResultRow
            v-for="person in searchResults"
            :key="person.personnel?.id ?? person.personnel_id"
            :person="person"
            @select="kioskStore.selectPersonFromResult"
          />
        </div>
        <button class="btn btn-secondary btn-lg p-3 w-100" @click="nextStep('search')">Volver</button>
      </div>

      <!-- PASO 2: REVISAR -->
      <div v-else-if="step === 'review'" class="text-center w-100">
        <h1 class="display-6 mb-4">Revisar Comidas</h1>

        <!-- ARREGLADO: Ahora lee correctamente los datos anidados de Flask -->
        <div v-if="currentPerson && currentPerson.personnel" class="bg-light p-3 rounded-4 mb-4 text-start w-100 shadow-sm" style="max-width: 600px; margin: 0 auto;">
          <h2 class="h4 fw-bold mb-1">{{ currentPerson.personnel.first_name }} {{ currentPerson.personnel.last_name }}</h2>
          <p class="text-muted mb-0 fs-5">DNI: {{ currentPerson.personnel.dni }} • Sector: {{ currentPerson.personnel.sector_name }}</p>
        </div>

        <div class="w-100 text-start" style="max-width: 600px; margin: 0 auto;">
          <MealStatusCard
            v-for="card in reviewCards"
            :key="card.key"
            :mealName="card.mealName"
            :status="card.status"
            :menuType="card.menuType"
            :modelValue="isInCart(card.mealName)"
            @update:modelValue="toggleCartItem(card.vianda)"
          />
        </div>

        <div class="d-flex justify-content-center gap-3 mt-4">
          <button class="btn btn-secondary btn-lg p-3" style="min-width: 150px; min-height: 48px;" @click="nextStep('search')">Volver</button>
          <button class="btn btn-primary btn-lg p-3" style="min-width: 150px; min-height: 48px;" @click="nextStep('summary')">Ir al Resumen</button>
        </div>
      </div>

      <!-- PASO 3: RESUMEN -->
      <div v-else-if="step === 'summary'" class="w-100" style="max-width: 700px; margin: 0 auto;">
        <h1 class="display-6 mb-4 text-center fw-bold">Confirmar Entrega</h1>

        <!-- ARREGLADO: Nombre corregido para el resumen -->
        <DeliverySummary
          :personName="currentPerson?.personnel ? `${currentPerson.personnel.first_name}${currentPerson.personnel.last_name}` : ''"
          :cart="cart"
        />

        <PickupPicker v-model="pickup" />

        <div class="d-flex justify-content-center gap-3 mt-5">
          <button class="btn btn-secondary btn-lg p-3 fw-bold" style="min-width: 180px; min-height: 60px; font-size: 1.2rem;" @click="nextStep('review')">Volver</button>
          <button class="btn btn-success btn-lg p-3 fw-bold shadow" style="min-width: 180px; min-height: 60px; font-size: 1.2rem;" :disabled="isSubmitting || cart.length === 0" @click="kioskStore.confirmDelivery()">
            <span v-if="isSubmitting" class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
            {{ isSubmitting ? 'Enviando...' : 'Confirmar' }}
          </button>
        </div>
      </div>

      <!-- PASO 4: ÉXITO -->
      <SuccessSplash v-else-if="step === 'success'" @newSearch="nextStep('search')" />

    </div>
  </div>
</template>
