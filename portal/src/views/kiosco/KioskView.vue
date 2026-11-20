<script setup>
import { computed, ref, onMounted, onUnmounted } from 'vue';
import { storeToRefs } from 'pinia';
import { useKioskStore } from '@/stores/kiosk';
import { useConfigurationStore } from '@/stores/configuration';
import { isValidDni } from '@/utils/personnelValidation.js';

import OfflineBanner from '@/components/kiosco/banners/OfflineBanner.vue';
import MealInProgressBanner from '@/components/kiosco/banners/MealInProgressBanner.vue';
import SearchDniPanel from '@/components/kiosco/search/SearchDniPanel.vue';
import SearchNamePanel from '@/components/kiosco/search/SearchNamePanel.vue';
import SearchSectorPanel from '@/components/kiosco/search/SearchSectorPanel.vue';
import MealStatusCard from '@/components/kiosco/delivery/MealStatusCard.vue';
import PickupPicker from '@/components/kiosco/delivery/PickupPicker.vue';
import PersonResultRow from '@/components/kiosco/search/PersonResultRow.vue';
import DeliverySummary from '@/components/kiosco/delivery/DeliverySummary.vue';
import SuccessSplash from '@/components/kiosco/delivery/SuccessSplash.vue';
import AppIcon from '@/components/ui/AppIcon.vue';

const kioskStore = useKioskStore();
const configStore = useConfigurationStore();
const {
  step,
  pickup,
  isSubmitting,
  cart,
  cartPeople,
  currentPerson,
  searchResults,
  errorMessage,
  apiOnline,
} = storeToRefs(kioskStore);

const searchMode = ref('dni');
// Remonta los paneles de búsqueda para limpiar DNI/nombre al hacer reset/idle.
const searchEpoch = ref(0);
let idleTimer;

const nextStep = (newStep) => {
  kioskStore.setStep(newStep);
};

function hardReset() {
  kioskStore.reset();
  searchMode.value = 'dni';
  searchEpoch.value += 1;
}

function mealStatus(vianda) {
  if (!vianda) return 'unauthorized';
  if (vianda.is_delivered) return 'delivered';
  return 'pending';
}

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

const isInCart = (vianda) => {
  const id = vianda?.request_detail_id;
  return id != null && cart.value.some((item) => item.request_detail_id === id);
};

const toggleCartItem = (vianda) => {
  const id = vianda?.request_detail_id;
  if (!vianda || id == null) return;

  const index = cart.value.findIndex((item) => item.request_detail_id === id);
  if (index >= 0) {
    cart.value.splice(index, 1);
    return;
  }

  const person = currentPerson.value?.personnel;
  cart.value.push({
    request_detail_id: id,
    mealName: vianda.meal_type || 'Comida',
    menuType: vianda.menu_type || 'General',
    personName: person ? `${person.first_name} ${person.last_name}` : 'Desconocido',
    personnelId: person?.id ?? null,
  });
};

const canConfirm = computed(() => {
  if (!apiOnline.value || isSubmitting.value || cart.value.length === 0) return false;
  if (pickup.value.mode === 'third') {
    const dni = String(pickup.value.dni || '').trim();
    const name = String(pickup.value.name || '').trim();
    return isValidDni(dni) && name.length > 0;
  }
  return pickup.value.personId != null || cartPeople.value.length === 1;
});

const resetIdleTimer = () => {
  clearTimeout(idleTimer);
  idleTimer = setTimeout(() => {
    hardReset();
  }, 60000);
};

onMounted(() => {
  kioskStore.startHealthPolling();
  window.addEventListener('pointerdown', resetIdleTimer);
  window.addEventListener('keydown', resetIdleTimer);
  resetIdleTimer();
});

onUnmounted(() => {
  window.removeEventListener('pointerdown', resetIdleTimer);
  window.removeEventListener('keydown', resetIdleTimer);
  clearTimeout(idleTimer);
  kioskStore.stopHealthPolling();
});
</script>

<template>
  <div class="d-flex flex-column h-100">
    <OfflineBanner />
    <MealInProgressBanner />

    <div
      v-if="errorMessage"
      class="position-absolute top-0 start-50 translate-middle-x mt-3"
      style="z-index: 1060; width: 90%; max-width: 500px"
    >
      <div
        class="alert alert-danger shadow-lg d-flex align-items-center gap-3 fs-5 fw-bold kiosk-fade-in-down"
        role="alert"
      >
        <AppIcon name="exclamation-octagon" :size="28" class="flex-shrink-0" />
        <span>{{ errorMessage }}</span>
      </div>
    </div>

    <div class="flex-grow-1 p-4 d-flex flex-column align-items-center justify-content-center">
      <!-- PASO 1: BUSCAR -->
      <div v-if="step === 'search'" class="text-center w-100">
        <h1 class="display-6 mb-4 fw-bold">Buscar Persona</h1>

        <div
          v-if="cart.length > 0"
          class="alert alert-info d-flex flex-wrap justify-content-between align-items-center gap-2 mb-4 mx-auto"
          style="max-width: 600px"
        >
          <span class="fw-semibold">
            {{ cartPeople.length }} persona(s) · {{ cart.length }} vianda(s) en el retiro
          </span>
          <button
            class="btn btn-primary fw-bold"
            type="button"
            style="min-height: 48px"
            @click="nextStep('summary')"
          >
            Ir al resumen
          </button>
        </div>

        <div class="d-flex justify-content-center mb-4">
          <div class="btn-group shadow-sm w-100" role="group" style="max-width: 400px">
            <input
              id="modeDni"
              v-model="searchMode"
              type="radio"
              class="btn-check"
              name="searchMode"
              value="dni"
            />
            <label class="btn btn-outline-primary p-3 fw-bold fs-5" for="modeDni">Por DNI</label>

            <input
              id="modeName"
              v-model="searchMode"
              type="radio"
              class="btn-check"
              name="searchMode"
              value="name"
            />
            <label class="btn btn-outline-primary p-3 fw-bold fs-5" for="modeName"
              >Por Nombre</label
            >

            <input
              id="modeSector"
              v-model="searchMode"
              type="radio"
              class="btn-check"
              name="searchMode"
              value="sector"
            />
            <label class="btn btn-outline-primary p-3 fw-bold fs-5" for="modeSector"
              >Por Sector</label
            >
          </div>
        </div>
        <SearchDniPanel v-if="searchMode === 'dni'" :key="'dni-' + searchEpoch" />
        <SearchNamePanel v-else-if="searchMode === 'name'" :key="'name-' + searchEpoch" />
        <SearchSectorPanel v-else-if="searchMode === 'sector'" :key="'sector-' + searchEpoch" />
      </div>

      <!-- PASO 1.5: RESULTADOS -->
      <div
        v-else-if="step === 'results'"
        class="text-center w-100"
        style="max-width: 600px; margin: 0 auto"
      >
        <h1 class="display-6 mb-4">Seleccionar Persona</h1>
        <div class="list-group text-start shadow-sm mb-4">
          <PersonResultRow
            v-for="person in searchResults"
            :key="person.personnel?.id ?? person.personnel_id"
            :person="person"
            @select="kioskStore.selectPersonFromResult"
          />
        </div>
        <button class="btn btn-secondary btn-lg p-3 w-100" @click="nextStep('search')">
          Volver
        </button>
      </div>

      <!-- PASO 2: REVISAR -->
      <div v-else-if="step === 'review'" class="text-center w-100">
        <h1 class="display-6 mb-4">Revisar Comidas</h1>

        <div
          v-if="currentPerson && currentPerson.personnel"
          class="bg-body border p-3 rounded-4 mb-4 text-start w-100 shadow-sm"
          style="max-width: 600px; margin: 0 auto"
        >
          <h2 class="h4 fw-bold mb-1">
            {{ currentPerson.personnel.first_name }} {{ currentPerson.personnel.last_name }}
          </h2>
          <p class="text-muted mb-0 fs-5">
            DNI: {{ currentPerson.personnel.dni }} • Sector:
            {{ currentPerson.personnel.sector_name }}
          </p>
        </div>

        <div class="w-100 text-start" style="max-width: 600px; margin: 0 auto">
          <MealStatusCard
            v-for="card in reviewCards"
            :key="card.key"
            :mealName="card.mealName"
            :status="card.status"
            :menuType="card.menuType"
            :modelValue="isInCart(card.vianda)"
            @update:modelValue="toggleCartItem(card.vianda)"
          />
        </div>

        <div class="d-flex justify-content-center flex-wrap gap-3 mt-4">
          <button
            class="btn btn-secondary btn-lg p-3"
            style="min-width: 150px; min-height: 48px"
            @click="nextStep('search')"
          >
            Volver
          </button>
          <button
            class="btn btn-outline-primary btn-lg p-3"
            style="min-width: 150px; min-height: 48px"
            :disabled="cart.length === 0"
            @click="nextStep('search')"
          >
            Sumar otra persona
          </button>
          <button
            class="btn btn-primary btn-lg p-3"
            style="min-width: 150px; min-height: 48px"
            :disabled="cart.length === 0"
            @click="nextStep('summary')"
          >
            Ir al Resumen
          </button>
        </div>
      </div>

      <!-- PASO 3: RESUMEN -->
      <div v-else-if="step === 'summary'" class="w-100" style="max-width: 700px; margin: 0 auto">
        <h1 class="display-6 mb-4 text-center fw-bold">Confirmar Entrega</h1>

        <DeliverySummary :cart="cart" />

        <PickupPicker v-model="pickup" :people="cartPeople" />

        <div class="d-flex justify-content-center gap-3 mt-5">
          <button
            class="btn btn-secondary btn-lg p-3 fw-bold"
            style="min-width: 180px; min-height: 60px; font-size: 1.2rem"
            @click="nextStep('search')"
          >
            Volver
          </button>
          <button
            class="btn btn-success btn-lg p-3 fw-bold shadow"
            style="min-width: 180px; min-height: 60px; font-size: 1.2rem"
            :disabled="!canConfirm"
            @click="kioskStore.confirmDelivery()"
          >
            <span
              v-if="isSubmitting"
              class="spinner-border spinner-border-sm me-2"
              role="status"
              aria-hidden="true"
            ></span>
            {{ isSubmitting ? 'Enviando...' : 'Confirmar' }}
          </button>
        </div>
      </div>

      <!-- PASO 4: ÉXITO -->
      <SuccessSplash v-else-if="step === 'success'" @newSearch="hardReset" />
    </div>
  </div>
</template>

<style scoped>
.kiosk-fade-in-down {
  animation: fadeInDown 0.3s ease-out;
}

@keyframes fadeInDown {
  from {
    opacity: 0;
    transform: translateY(-12px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>
