<script setup>
import { ref, computed, watch } from 'vue';
import { useModalFocus } from '../../../composables/useModalFocus.js';
import AppIcon from '../../ui/AppIcon.vue';

const props = defineProps({
  show: {
    type: Boolean,
    default: false,
  },
  orderId: {
    type: [Number, String],
    default: null,
  },
  loading: {
    type: Boolean,
    default: false,
  },
  errorMessage: {
    type: String,
    default: '',
  },
  fieldError: {
    type: String,
    default: '',
  },
});

const emit = defineEmits(['close', 'confirm', 'clear-error']);

const reason = defineModel('reason', {
  type: String,
  default: '',
});

const { modalRef, focusModal } = useModalFocus();
const touched = ref(false);

watch(
  () => props.show,
  (isOpen) => {
    if (isOpen) {
      touched.value = false;
      focusModal();
    }
  },
);

const isBlank = computed(() => !reason.value || !reason.value.trim());
const invalidReasonMessage = computed(() => {
  if (props.fieldError) return props.fieldError;
  if (touched.value && isBlank.value) return 'El motivo de rechazo es obligatorio.';
  return '';
});

function handleClose() {
  if (props.loading) return;
  emit('close');
}

function handleConfirm() {
  touched.value = true;
  if (isBlank.value || props.loading) return;
  emit('confirm', reason.value.trim());
}
</script>

<template>
  <div
    v-if="show"
    ref="modalRef"
    class="modal fade show d-block"
    tabindex="-1"
    role="dialog"
    aria-modal="true"
    aria-labelledby="rejectModalTitle"
    style="background-color: rgba(15, 23, 42, 0.55); backdrop-filter: blur(4px); z-index: 1055"
    @click.self="handleClose"
    @keydown.esc="handleClose"
  >
    <div class="modal-dialog modal-dialog-centered" role="document">
      <div class="modal-content border-0 shadow">
        <div class="modal-header border-bottom py-3 px-4">
          <div class="d-flex align-items-center gap-2">
            <span class="p-2 rounded-circle border text-danger d-inline-flex">
              <AppIcon name="trash" :size="18" />
            </span>
            <h5 id="rejectModalTitle" class="modal-title fw-bold mb-0">Rechazar Pedido</h5>
          </div>
          <button
            type="button"
            class="btn-close"
            aria-label="Cerrar"
            :disabled="loading"
            @click="handleClose"
          ></button>
        </div>

        <div class="modal-body py-3 px-4">
          <div
            v-if="errorMessage"
            class="alert alert-danger alert-dismissible d-flex align-items-center gap-2 mb-3 small"
            role="alert"
          >
            <div class="flex-grow-1">{{ errorMessage }}</div>
            <button
              type="button"
              class="btn-close"
              aria-label="Cerrar alerta"
              @click="emit('clear-error')"
            ></button>
          </div>

          <p class="text-secondary small mb-3">
            Esta acción rechazará completamente el pedido. Las viandas no estarán disponibles para
            su entrega en el comedor, pero el pedido quedará visible en el historial y auditoría.
          </p>

          <div class="mb-2">
            <label for="rejectionReasonInput" class="form-label small fw-semibold text-secondary">
              MOTIVO DEL RECHAZO <span class="text-danger">*</span>
            </label>
            <textarea
              id="rejectionReasonInput"
              v-model="reason"
              class="form-control"
              :class="{ 'is-invalid': Boolean(invalidReasonMessage) }"
              rows="3"
              maxlength="500"
              placeholder="Indique claramente la justificación del rechazo..."
              :disabled="loading"
              aria-describedby="rejectionReasonFeedback rejectionReasonCounter"
              required
              @blur="touched = true"
              @input="emit('clear-error')"
            ></textarea>
            <div
              v-if="invalidReasonMessage"
              id="rejectionReasonFeedback"
              class="invalid-feedback d-block"
            >
              {{ invalidReasonMessage }}
            </div>
            <div
              id="rejectionReasonCounter"
              class="d-flex justify-content-between mt-1 text-muted small"
            >
              <span>Obligatorio para trazabilidad</span>
              <span>{{ reason.length }} / 500</span>
            </div>
          </div>
        </div>

        <div class="modal-footer border-top py-2 px-4">
          <button
            type="button"
            class="btn btn-sm btn-outline-secondary"
            :disabled="loading"
            @click="handleClose"
          >
            Cancelar
          </button>
          <button
            type="button"
            class="btn btn-sm btn-danger d-inline-flex align-items-center gap-2"
            :disabled="isBlank || loading"
            @click="handleConfirm"
          >
            <span
              v-if="loading"
              class="spinner-border spinner-border-sm"
              role="status"
              aria-hidden="true"
            ></span>
            <AppIcon v-else name="trash" :size="14" />
            Confirmar Rechazo
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
