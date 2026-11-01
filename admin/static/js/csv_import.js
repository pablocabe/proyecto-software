/**
 * Validación cliente del modal de importación CSV.
 * Usar class="js-csv-import" en el <form> y data-csv-columns="col1,col2,...".
 * Rechaza vacío, extensión distinta de .csv y cabeceras faltantes.
 */
(function () {
  function requiredColumnsOf(form) {
    const raw = (form.getAttribute('data-csv-columns') || '').trim();
    if (!raw) return [];
    return raw
      .split(',')
      .map(function (col) {
        return col.trim().toLowerCase();
      })
      .filter(Boolean);
  }

  function feedbackEl(input) {
    const wrap = input.closest('.mb-3') || input.parentElement;
    return wrap ? wrap.querySelector('[data-csv-feedback]') : null;
  }

  function setInvalid(input, message) {
    input.setCustomValidity(message);
    input.classList.add('is-invalid');
    const feedback = feedbackEl(input);
    if (feedback) feedback.textContent = message;
    input.reportValidity();
  }

  function clearInvalid(input) {
    input.setCustomValidity('');
    input.classList.remove('is-invalid');
    const feedback = feedbackEl(input);
    if (feedback) {
      feedback.textContent = 'Seleccioná un archivo .csv con las columnas indicadas.';
    }
  }

  function parseHeader(text) {
    const firstLine =
      String(text || '')
        .replace(/^\uFEFF/, '')
        .split(/\r?\n/)
        .find(function (line) {
          return line.trim().length > 0;
        }) || '';
    return firstLine.split(',').map(function (cell) {
      return cell.trim().replace(/^"|"$/g, '').toLowerCase();
    });
  }

  function hasDataRows(text) {
    const lines = String(text || '')
      .replace(/^\uFEFF/, '')
      .split(/\r?\n/)
      .map(function (line) {
        return line.trim();
      })
      .filter(Boolean);
    return lines.length > 1;
  }

  function validateCsvText(text, required) {
    if (!String(text || '').trim()) {
      return 'El archivo está vacío.';
    }
    const headers = parseHeader(text);
    if (!headers.length || (headers.length === 1 && !headers[0])) {
      return 'El archivo no tiene cabecera CSV.';
    }
    const missing = required.filter(function (col) {
      return headers.indexOf(col) === -1;
    });
    if (missing.length) {
      return 'Faltan columnas: ' + missing.join(', ') + '.';
    }
    if (!hasDataRows(text)) {
      return 'El archivo no tiene filas de datos.';
    }
    return null;
  }

  document.addEventListener('change', function (event) {
    const input = event.target;
    if (!(input instanceof HTMLInputElement) || input.type !== 'file') return;
    const form = input.closest('form.js-csv-import');
    if (!form) return;
    clearInvalid(input);
  });

  document.addEventListener('submit', function (event) {
    const form = event.target;
    if (!(form instanceof HTMLFormElement) || !form.classList.contains('js-csv-import')) {
      return;
    }

    const input = form.querySelector('input[type="file"][name="csv_file"]');
    if (!(input instanceof HTMLInputElement)) return;

    clearInvalid(input);

    if (!form.checkValidity()) {
      event.preventDefault();
      event.stopPropagation();
      form.classList.add('was-validated');
      return;
    }

    const file = input.files && input.files[0];
    if (!file) {
      event.preventDefault();
      event.stopPropagation();
      setInvalid(input, 'Seleccioná un archivo .csv.');
      return;
    }

    if (!file.name.toLowerCase().endsWith('.csv')) {
      event.preventDefault();
      event.stopPropagation();
      setInvalid(input, 'El archivo debe tener formato .csv.');
      return;
    }

    if (file.size === 0) {
      event.preventDefault();
      event.stopPropagation();
      setInvalid(input, 'El archivo está vacío.');
      return;
    }

    event.preventDefault();
    event.stopPropagation();

    const required = requiredColumnsOf(form);
    const reader = new FileReader();
    reader.onload = function () {
      const error = validateCsvText(reader.result, required);
      if (error) {
        setInvalid(input, error);
        return;
      }
      HTMLFormElement.prototype.submit.call(form);
    };
    reader.onerror = function () {
      setInvalid(input, 'No se pudo leer el archivo.');
    };
    reader.readAsText(file);
  });
})();
