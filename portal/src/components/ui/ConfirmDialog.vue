<script setup>
import { useModalFocus } from '../../composables/useModalFocus.js';

const props = defineProps({
  title: {
    type: String,
    default: 'Confirmar acción',
  },
  message: {
    type: String,
    required: true,
  },
  confirmText: {
    type: String,
    default: 'Confirmar',
  },
  cancelText: {
    type: String,
    default: 'Cancelar',
  },
  confirmVariant: {
    type: String,
    default: 'danger',
  },
  pending: {
    type: Boolean,
    default: false,
  },
});

const emit = defineEmits(['confirm', 'cancel']);
const { modalRef } = useModalFocus();

function handleCancel() {
  if (props.pending) return;
  emit('cancel');
}

function handleConfirm() {
  if (props.pending) return;
  emit('confirm');
}
</script>

<template>
  <!-- Usamos d-block y un fondo semitransparente para simular el backdrop de Bootstrap sin necesidad de inicializar su JS por cada instancia -->
  <div
    ref="modalRef"
    class="modal fade show d-block"
    tabindex="-1"
    style="background: rgba(0, 0, 0, 0.5)"
    role="dialog"
    aria-modal="true"
    aria-labelledby="confirmDialogTitle"
    @click.self="handleCancel"
    @keydown.esc="handleCancel"
  >
    <div class="modal-dialog modal-dialog-centered">
      <div class="modal-content">
        <div class="modal-header">
          <h5 id="confirmDialogTitle" class="modal-title">{{ title }}</h5>
          <button
            type="button"
            class="btn-close"
            :disabled="pending"
            aria-label="Cerrar"
            @click="handleCancel"
          ></button>
        </div>
        <div class="modal-body">
          <p class="mb-0">{{ message }}</p>
        </div>
        <div class="modal-footer">
          <button
            type="button"
            class="btn btn-outline-secondary"
            :disabled="pending"
            @click="handleCancel"
          >
            {{ cancelText }}
          </button>
          <button
            type="button"
            class="btn"
            :class="`btn-${confirmVariant}`"
            :disabled="pending"
            @click="handleConfirm"
          >
            <span
              v-if="pending"
              class="spinner-border spinner-border-sm me-1"
              role="status"
              aria-hidden="true"
            ></span>
            {{ confirmText }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
