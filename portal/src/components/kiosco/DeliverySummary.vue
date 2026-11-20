<script setup>
defineProps({
  personName: { type: String, default: 'Desconocido' },
  cart: { type: Array, required: true }
});
</script>

<template>
  <div class="card border-2 border-primary shadow-sm rounded-4 text-start mb-4">
    <div class="card-header bg-primary text-white p-3 rounded-top-3">
      <h5 class="mb-0 fw-bold fs-4">Resumen del retiro</h5>
    </div>
    <div class="card-body p-4">
      <h5 class="fw-bold fs-4 border-bottom pb-2">{{ personName }}</h5>
      <ul class="list-unstyled mb-0 fs-5 mt-3">
        <li v-if="cart.length === 0" class="text-danger fw-semibold">
          No seleccionaste ninguna vianda.
        </li>
        <li v-for="(item, index) in cart" :key="index" class="mb-2 d-flex align-items-center gap-2">
          ✅ <span class="fw-semibold">{{ item.mealName }}</span>
          <span class="badge bg-secondary ms-auto fs-6">{{ item.menuType }}</span>
        </li>
      </ul>
    </div>
  </div>
</template>
