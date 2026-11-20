<script setup>
import { ref, computed } from 'vue';
import { useKioskStore } from '@/stores/kiosk';
import NumPad from '@/components/kiosco/NumPad.vue';

const kioskStore = useKioskStore();
const searchDni = ref('');

// Validación: el DNI debe tener entre 7 y 9 dígitos
const isDniValid = computed(() => searchDni.value.length >= 7 && searchDni.value.length <= 9);
const showValidationError = computed(() => searchDni.value.length > 0 && !isDniValid.value);

const handleSearch = (dni) => {
  if (isDniValid.value) {
    kioskStore.searchByDni(dni);
  } else {
    // Si toca buscar con un DNI inválido, disparamos el error del sistema
    kioskStore.setErrorMessage('Verificá el número de DNI ingresado.');
  }
};
</script>

<template>
  <div class="d-flex flex-column align-items-center w-100">
    <NumPad v-model="searchDni" @search="handleSearch" />

    <!-- Espacio reservado para el mensaje de error para que la UI no salte -->
    <div style="height: 30px;" class="mt-3">
      <span v-if="showValidationError" class="text-danger fw-bold fs-5 shadow-sm bg-white p-2 rounded">
        ⚠️ El DNI debe tener entre 7 y 8 números
      </span>
    </div>
  </div>
</template>
