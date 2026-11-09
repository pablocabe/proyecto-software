// Directiva personalizada para tooltips de Bootstrap 5.
// Inicializa el Tooltip en el elemento y destruye la instancia al desmontarse
// para evitar fugas de memoria.

import bootstrap from 'bootstrap/dist/js/bootstrap.bundle.min.js';

const { Tooltip } = bootstrap;

export const vTooltip = {
  mounted(el, binding) {
    const title = binding.value || el.getAttribute('title') || '';
    if (!title) return;

    el.setAttribute('data-bs-toggle', 'tooltip');
    el.setAttribute('data-bs-title', title);
    // Remover title nativo para que no aparezca el tooltip gris feo del navegador
    el.removeAttribute('title');

    el._bsTooltip = new Tooltip(el, {
      trigger: 'hover focus',
      placement: binding.arg || 'top',
    });
  },

  updated(el, binding) {
    if (el._bsTooltip) {
      const newTitle = binding.value || '';
      el._bsTooltip.setContent({ '.tooltip-inner': newTitle });
    }
  },

  unmounted(el) {
    if (el._bsTooltip) {
      el._bsTooltip.dispose();
      delete el._bsTooltip;
    }
  },
};
