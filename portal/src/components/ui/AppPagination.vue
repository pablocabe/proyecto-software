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

/**
 * Calcula las páginas visibles con elipsis ('...') cuando hay muchas páginas
 * para evitar desborde horizontal en pantallas chicas o listados largos.
 */
const visiblePages = computed(() => {
  const total = props.totalPages;
  const current = props.page;
  if (total <= 7) {
    return Array.from({ length: total }, (_, i) => i + 1);
  }

  const pages = [1];
  const start = Math.max(2, current - 1);
  const end = Math.min(total - 1, current + 1);

  if (start > 2) pages.push('...');
  for (let p = start; p <= end; p += 1) {
    pages.push(p);
  }
  if (end < total - 1) pages.push('...');
  pages.push(total);

  return pages;
});

function changePage(newPage) {
  if (typeof newPage !== 'number') return;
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

    <ul class="pagination pagination-sm flex-wrap mb-0">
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

      <li
        v-for="(item, idx) in visiblePages"
        :key="`${item}-${idx}`"
        class="page-item"
        :class="{ active: page === item, disabled: item === '...' }"
      >
        <span v-if="item === '...'" class="page-link" aria-hidden="true">&hellip;</span>
        <button
          v-else
          class="page-link"
          type="button"
          :aria-current="page === item ? 'page' : undefined"
          @click="changePage(item)"
        >
          {{ item }}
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
