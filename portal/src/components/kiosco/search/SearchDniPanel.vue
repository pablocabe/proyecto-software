<script setup>
import { computed, ref } from 'vue';
import { useKioskStore } from '@/stores/kiosk';
import NumPad from '@/components/kiosco/search/NumPad.vue';
import { isValidDni } from '@/utils/personnelValidation.js';

const kioskStore = useKioskStore();
const searchDni = ref('');

const isDniValid = computed(() => isValidDni(searchDni.value));
const showValidationError = computed(() => searchDni.value.length > 0 && !isDniValid.value);

// NumPad solo emite search si el DNI ya es 7 u 8.
function handleSearch(dni) {
  kioskStore.searchByDni(dni);
}
</script>

<template>
  <div class="d-flex flex-column align-items-center w-100">
    <label for="kiosk-search-dni" class="form-label fw-bold fs-4">DNI</label>
    <NumPad
      input-id="kiosk-search-dni"
      aria-label="DNI"
      v-model="searchDni"
      @search="handleSearch"
    />

    <div class="mt-3" style="height: 30px">
      <span v-if="showValidationError" class="text-danger fw-bold fs-5 shadow-sm p-2 rounded">
        El DNI debe tener 7 u 8 números
      </span>
    </div>
  </div>
</template>
