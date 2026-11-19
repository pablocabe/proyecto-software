<script setup>
import AppIcon from '@/components/ui/AppIcon.vue';

defineProps({
  cart: { type: Array, required: true },
});
</script>

<template>
  <div class="card border-2 border-primary shadow-sm rounded-4 text-start mb-4">
    <div class="card-header bg-primary text-white p-3 rounded-top-3">
      <h5 class="mb-0 fw-bold fs-4">Resumen del retiro</h5>
    </div>
    <div class="card-body p-4">
      <ul class="list-unstyled mb-0 fs-5">
        <li v-if="cart.length === 0" class="text-danger fw-semibold">
          No seleccionaste ninguna vianda.
        </li>
        <li
          v-for="item in cart"
          :key="item.request_detail_id"
          class="mb-2 d-flex align-items-center gap-2 flex-wrap"
        >
          <span class="text-success d-inline-flex align-items-center" aria-hidden="true">
            <AppIcon name="check-circle-fill" :size="20" />
          </span>
          <span class="fw-semibold">{{ item.personName }}</span>
          <span>· {{ item.mealName }}</span>
          <span class="badge badge-meal ms-auto fs-6">{{ item.menuType }}</span>
        </li>
      </ul>
    </div>
  </div>
</template>
