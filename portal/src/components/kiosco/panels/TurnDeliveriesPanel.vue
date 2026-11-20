<script setup>
import { computed, onMounted, ref } from 'vue';
import { useKioskStore } from '@/stores/kiosk';
import { getTurnDeliveries } from '@/services/deliveries.js';
import { readPaginated } from '@/services/pagination.js';
import { getTodayApiDate, toDisplayTime } from '@/utils/dates.js';
import { messageForApiError } from '@/utils/httpErrors.js';
import KioskSideDrawer from './KioskSideDrawer.vue';

const emit = defineEmits(['close']);
const kioskStore = useKioskStore();

const recentDeliveries = ref([]);
const page = ref(1);
const total = ref(0);
const loading = ref(true);
const loadingMore = ref(false);
const errorMessage = ref('');
const hasMealInProgress = ref(true);

const hasMore = computed(() => recentDeliveries.value.length < total.value);

async function loadTurnDeliveries() {
  const mealTypeId = kioskStore.mealInProgressId;
  if (!mealTypeId) {
    hasMealInProgress.value = false;
    errorMessage.value = 'No hay comida en curso. Elegila desde el banner.';
    loading.value = false;
    return;
  }

  hasMealInProgress.value = true;
  loading.value = true;
  errorMessage.value = '';
  try {
    const parsed = readPaginated(
      await getTurnDeliveries(getTodayApiDate(), mealTypeId, 1),
    );
    recentDeliveries.value = parsed.items;
    page.value = parsed.page || 1;
    total.value = parsed.total || 0;
  } catch (error) {
    errorMessage.value = messageForApiError(error, 'No se pudieron cargar las entregas del turno.');
  } finally {
    loading.value = false;
  }
}

async function loadMore() {
  if (!hasMore.value || loadingMore.value) return;

  const mealTypeId = kioskStore.mealInProgressId;
  if (!mealTypeId) return;

  loadingMore.value = true;
  errorMessage.value = '';
  try {
    const nextPage = page.value + 1;
    const parsed = readPaginated(
      await getTurnDeliveries(getTodayApiDate(), mealTypeId, nextPage),
    );
    recentDeliveries.value = [...recentDeliveries.value, ...parsed.items];
    page.value = parsed.page || nextPage;
    total.value = parsed.total || total.value;
  } catch (error) {
    errorMessage.value = messageForApiError(error, 'No se pudieron cargar más entregas.');
  } finally {
    loadingMore.value = false;
  }
}

onMounted(() => {
  loadTurnDeliveries();
});
</script>

<template>
  <KioskSideDrawer
    title="Entregas del Turno"
    header-class="bg-primary text-white"
    @close="emit('close')"
  >
    <p v-if="loading" class="text-muted mb-4">Cargando entregas...</p>
    <div v-else-if="errorMessage && recentDeliveries.length === 0" class="mb-4">
      <p class="text-danger mb-2">{{ errorMessage }}</p>
      <button
        v-if="hasMealInProgress"
        type="button"
        class="btn btn-outline-primary btn-sm"
        @click="loadTurnDeliveries"
      >
        Reintentar
      </button>
    </div>
    <p v-else-if="recentDeliveries.length === 0" class="text-muted mb-4">
      Aún no hay viandas retiradas en este turno.
    </p>
    <template v-else>
      <p class="text-muted mb-2">Últimas viandas retiradas en este turno:</p>
      <p v-if="hasMore" class="text-muted small mb-3">
        Mostrando {{ recentDeliveries.length }} de {{ total }}
      </p>
      <div class="list-group mb-3">
        <div v-for="item in recentDeliveries" :key="item.id" class="list-group-item p-3">
          <div class="d-flex w-100 justify-content-between align-items-center mb-1">
            <h6 class="mb-0 fw-bold">
              {{ item.meal?.personnel?.name || 'Persona sin nombre' }}
            </h6>
            <small class="text-muted fw-semibold">{{ toDisplayTime(item.delivered_at) }}</small>
          </div>
          <p class="mb-0 fs-6">
            {{ item.meal?.meal_type || 'Comida' }} ({{ item.meal?.menu_type || 'General' }})
          </p>
          <small class="text-muted">Sector: {{ item.meal?.sector?.name || 'Sin sector' }}</small>
        </div>
      </div>
      <p v-if="errorMessage" class="text-danger small mb-2">{{ errorMessage }}</p>
      <button
        v-if="hasMore"
        type="button"
        class="btn btn-outline-primary btn-sm w-100"
        :disabled="loadingMore"
        @click="loadMore"
      >
        {{ loadingMore ? 'Cargando…' : 'Cargar más' }}
      </button>
    </template>
  </KioskSideDrawer>
</template>
