<script setup>
import { computed } from 'vue';

const props = defineProps({
  page: {
    type: Number,
    required: true,
  },
  totalPages: {
    type: Number,
    required: true,
  },
  totalItems: {
    type: Number,
    default: null,
  },
  itemLabel: {
    type: String,
    default: 'registros',
  },
});

const emit = defineEmits(['update:page']);

const hasMultiplePages = computed(() => props.totalPages > 1);

function changePage(newPage) {
  if (newPage < 1 || newPage > props.totalPages || newPage === props.page) return;
  emit('update:page', newPage);
}
</script>

<template>
  <nav
    v-if="hasMultiplePages"
    class="d-flex flex-column flex-sm-row justify-content-between align-items-center gap-2 mt-3"
    aria-label="Navegación de páginas"
  >
    <span class="small text-muted">
      Página {{ page }} de {{ totalPages }}
      <template v-if="totalItems !== null"> (Total: {{ totalItems }} {{ itemLabel }}) </template>
    </span>

    <ul class="pagination pagination-sm mb-0">
      <li class="page-item" :class="{ disabled: page <= 1 }">
        <button
          class="page-link"
          type="button"
          :disabled="page <= 1"
          aria-label="Página anterior"
          @click="changePage(page - 1)"
        >
          Anterior
        </button>
      </li>

      <li v-for="p in totalPages" :key="p" class="page-item" :class="{ active: page === p }">
        <button
          class="page-link"
          type="button"
          :aria-current="page === p ? 'page' : undefined"
          @click="changePage(p)"
        >
          {{ p }}
        </button>
      </li>

      <li class="page-item" :class="{ disabled: page >= totalPages }">
        <button
          class="page-link"
          type="button"
          :disabled="page >= totalPages"
          aria-label="Página siguiente"
          @click="changePage(page + 1)"
        >
          Siguiente
        </button>
      </li>
    </ul>
  </nav>
</template>
