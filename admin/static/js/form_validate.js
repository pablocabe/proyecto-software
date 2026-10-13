/**
 * Validación nativa HTML5 en formularios con novalidate.
 * Usar class="js-native-validate" en el <form>.
 */
(function () {
    document.addEventListener("submit", function (event) {
        const form = event.target;
        if (!(form instanceof HTMLFormElement) || !form.classList.contains("js-native-validate")) {
            return;
        }
        if (!form.checkValidity()) {
            event.preventDefault();
            event.stopPropagation();
            form.classList.add("was-validated");
            const firstInvalid = form.querySelector(":invalid");
            if (firstInvalid) firstInvalid.focus();
        }
    });

    document.addEventListener("input", function (event) {
        const el = event.target;
        if (!(el instanceof HTMLElement) || !el.classList.contains("is-invalid")) return;
        if (el.closest("form.js-native-validate")) {
            el.classList.remove("is-invalid");
        }
    });
})();
