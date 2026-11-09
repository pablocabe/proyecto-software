/**
 * El fin de cada comida tiene que ser posterior al inicio.
 * Corre en la captura del submit, antes de form_validate.js.
 */
(function () {
  const pairs = [
    ['breakfast_start', 'breakfast_end'],
    ['lunch_start', 'lunch_end'],
    ['snack_start', 'snack_end'],
    ['dinner_start', 'dinner_end'],
  ];

  function inputNamed(form, name) {
    const el = form.elements.namedItem(name);
    return el instanceof HTMLInputElement ? el : null;
  }

  const WINDOW_MESSAGE = 'El fin tiene que ser posterior al inicio.';
  const CLOCK_MESSAGE = 'Ingresá una hora válida.';

  function feedbackOf(input) {
    const sibling = input.nextElementSibling;
    return sibling && sibling.classList.contains('invalid-feedback') ? sibling : null;
  }

  function checkWindows(form) {
    pairs.forEach(function (pair) {
      const start = inputNamed(form, pair[0]);
      const end = inputNamed(form, pair[1]);
      if (!start || !end) {
        return;
      }
      const windowInvalid = Boolean(start.value && end.value && end.value <= start.value);
      end.setCustomValidity(windowInvalid ? WINDOW_MESSAGE : '');
      const feedback = feedbackOf(end);
      if (!feedback) {
        return;
      }
      feedback.textContent = windowInvalid ? WINDOW_MESSAGE : CLOCK_MESSAGE;
      if (!windowInvalid) {
        feedback.classList.remove('d-block');
      }
    });
  }

  document.addEventListener(
    'submit',
    function (event) {
      const form = event.target;
      if (!(form instanceof HTMLFormElement) || !form.classList.contains('js-settings-hours')) {
        return;
      }
      checkWindows(form);
    },
    true,
  );

  document.addEventListener('input', function (event) {
    const el = event.target;
    if (!(el instanceof HTMLInputElement) || !el.form) {
      return;
    }
    if (!el.form.classList.contains('js-settings-hours')) {
      return;
    }
    checkWindows(el.form);
  });
})();
