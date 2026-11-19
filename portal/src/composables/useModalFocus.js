// Composable reutilizable para administrar el ref y el foco accesible de modales.
import { ref, watch, onMounted, nextTick } from 'vue';

/**
 * Maneja el ref del contenedor del modal y le aplica foco accesible al abrirse o montarse.
 * @param {(() => boolean)|null} [showGetter=null] - Getter reactivo (`() => props.show`). Si se omite, enfoca en `onMounted`.
 * @return {{ modalRef: import('vue').Ref<HTMLElement|null>, focusModal: () => Promise<void> }}
 */
export function useModalFocus(showGetter = null) {
  const modalRef = ref(null);

  async function focusModal() {
    await nextTick();
    modalRef.value?.focus();
  }

  if (typeof showGetter === 'function') {
    watch(showGetter, (isOpen) => {
      if (isOpen) focusModal();
    });
  } else {
    onMounted(() => {
      focusModal();
    });
  }

  return { modalRef, focusModal };
}
