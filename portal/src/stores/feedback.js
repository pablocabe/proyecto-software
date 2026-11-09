import { defineStore } from 'pinia';
import { ref } from 'vue';

export const useFeedbackStore = defineStore('feedback', () => {
  const messages = ref([]);
  let nextId = 0;

  function push(message, type) {
    const id = nextId++;
    messages.value.push({ id, message, type });
    // Se oculta solo a los 5 segundos
    setTimeout(() => dismiss(id), 5000);
  }

  function dismiss(id) {
    messages.value = messages.value.filter((m) => m.id !== id);
  }

  //Helpers para las vistas
  const success = (msg) => push(msg, 'success');
  const error = (msg) => push(msg, 'danger');
  const warning = (msg) => push(msg, 'warning');
  const info = (msg) => push(msg, 'info');

  return {
    messages,
    dismiss,
    success,
    error,
    warning,
    info,
    setSuccess: success,
    setGlobalError: error,
  };
});
