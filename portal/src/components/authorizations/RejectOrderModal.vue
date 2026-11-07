<script setup>
import { computed } from 'vue';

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
});

const emit = defineEmits(['close', 'confirm']);

const reason = defineModel('reason', {
  type: String,
  default: '',
});

const isBlank = computed(() => !reason.value || !reason.value.trim());

function handleClose() {
  if (props.loading) return;
  emit('close');
}

function handleConfirm() {
  if (isBlank.value || props.loading) return;
  emit('confirm', reason.value.trim());
}
</script>

<template>
  <div
    v-if="show"
    class="modal fade show d-block"
    tabindex="-1"
    role="dialog"
    aria-modal="true"
    aria-labelledby="rejectModalTitle"
    style="background-color: rgba(15, 23, 42, 0.55); backdrop-filter: blur(4px); z-index: 1055"
    @click.self="handleClose"
  >
    <div class="modal-dialog modal-dialog-centered" role="document">
      <div class="modal-content border-0 shadow">
        <div class="modal-header border-bottom py-3 px-4">
          <div class="d-flex align-items-center gap-2">
            <span class="p-2 rounded-circle bg-danger-subtle text-danger d-inline-flex">
              <svg
                xmlns="http://www.w3.org/2000/svg"
                width="18"
                height="18"
                fill="currentColor"
                viewBox="0 0 16 16"
              >
                <path
                  d="M5.5 5.5A.5.5 0 0 1 6 6v6a.5.5 0 0 1-1 0V6a.5.5 0 0 1 .5-.5zm2.5 0a.5.5 0 0 1 .5.5v6a.5.5 0 0 1-1 0V6a.5.5 0 0 1 .5-.5zm3 .5a.5.5 0 0 0-1 0v6a.5.5 0 0 0 1 0V6z"
                />
                <path
                  fill-rule="evenodd"
                  d="M14.5 3a1 1 0 0 1-1 1H13v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V4h-.5a1 1 0 0 1-1-1V2a1 1 0 0 1 1-1H6a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1h3.5a1 1 0 0 1 1 1v1zM4.118 4 4 4.059V13a1 1 0 0 0 1 1h6a1 1 0 0 0 1-1V4.059L11.882 4H4.118zM2.5 3V2h11v1h-11z"
                />
              </svg>
            </span>
            <h5 id="rejectModalTitle" class="modal-title fw-bold text-dark mb-0">
              Rechazar Pedido #{{ orderId }}
            </h5>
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
              rows="3"
              maxlength="500"
              placeholder="Indique claramente la justificación del rechazo..."
              :disabled="loading"
              required
            ></textarea>
            <div class="d-flex justify-content-between mt-1 text-muted small">
              <span>Obligatorio para trazabilidad</span>
              <span>{{ reason.length }} / 500</span>
            </div>
          </div>
        </div>

        <div class="modal-footer border-top bg-light py-2 px-4">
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
            <svg
              v-else
              xmlns="http://www.w3.org/2000/svg"
              width="14"
              height="14"
              fill="currentColor"
              viewBox="0 0 16 16"
            >
              <path
                d="M5.5 5.5A.5.5 0 0 1 6 6v6a.5.5 0 0 1-1 0V6a.5.5 0 0 1 .5-.5zm2.5 0a.5.5 0 0 1 .5.5v6a.5.5 0 0 1-1 0V6a.5.5 0 0 1 .5-.5zm3 .5a.5.5 0 0 0-1 0v6a.5.5 0 0 0 1 0V6z"
              />
              <path
                fill-rule="evenodd"
                d="M14.5 3a1 1 0 0 1-1 1H13v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V4h-.5a1 1 0 0 1-1-1V2a1 1 0 0 1 1-1H6a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1h3.5a1 1 0 0 1 1 1v1zM4.118 4 4 4.059V13a1 1 0 0 0 1 1h6a1 1 0 0 0 1-1V4.059L11.882 4H4.118zM2.5 3V2h11v1h-11z"
              />
            </svg>
            Confirmar Rechazo
          </button>
        </div>
      </div>
    </div>
  </div>
</template>
