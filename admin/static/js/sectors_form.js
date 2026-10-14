/**
 * Formularios de sectores (página completa y modales).
 * En modal: valida por AJAX sin redirigir a /edit.
 */
(function () {
    function syncChiefPickerItem(checkbox) {
        const item = checkbox.closest(".chief-picker-item");
        if (!item) return;
        item.classList.toggle("is-selected", checkbox.checked);
        let badge = item.querySelector(".chief-picker-badge");
        if (checkbox.checked && !badge) {
            badge = document.createElement("span");
            badge.className = "badge badge-role chief-picker-badge";
            badge.textContent = "Asignado";
            item.appendChild(badge);
        } else if (!checkbox.checked && badge) {
            badge.remove();
        }
    }

    function clearFieldErrors(form) {
        form.querySelectorAll(".is-invalid").forEach(function (el) {
            el.classList.remove("is-invalid");
        });
    }

    document.addEventListener("hidden.bs.modal", function (event) {
        const modal = event.target;
        const form = modal.querySelector("form.sector-form");
        if (!form) return;
        form.classList.remove("was-validated");
        clearFieldErrors(form);
        const globalErr = form.querySelector(".form-global-error");
        if (globalErr) {
            globalErr.classList.add("d-none");
            globalErr.textContent = "";
        }
    });

    document.addEventListener("input", function (event) {
        if (event.target && event.target.classList.contains("is-invalid")) {
            event.target.classList.remove("is-invalid");
        }
    });

    document.addEventListener("change", function (event) {
        const el = event.target;
        if (!el) return;
        if (el.classList.contains("is-invalid")) {
            el.classList.remove("is-invalid");
        }
        if (el.classList.contains("chief-picker-check")) {
            syncChiefPickerItem(el);
            const picker = el.closest("[data-chief-picker]");
            if (picker) picker.classList.remove("is-invalid");
        }
    });

    document.addEventListener("submit", async function (event) {
        const form = event.target;
        if (!(form instanceof HTMLFormElement) || !form.classList.contains("sector-form")) return;

        const modal = form.closest(".modal");
        if (!modal) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
                form.classList.add("was-validated");
            }
            return;
        }

        event.preventDefault();
        event.stopPropagation();

        clearFieldErrors(form);
        const globalErr = form.querySelector(".form-global-error");
        if (globalErr) {
            globalErr.classList.add("d-none");
            globalErr.textContent = "";
        }

        if (!form.checkValidity()) {
            form.classList.add("was-validated");
            const firstInvalid = form.querySelector(":invalid");
            if (firstInvalid) firstInvalid.focus();
            return;
        }

        const submitBtn = form.querySelector('button[type="submit"]');
        if (submitBtn) submitBtn.disabled = true;

        try {
            const response = await fetch(form.action, {
                method: "POST",
                body: new FormData(form),
                headers: {
                    "Accept": "application/json",
                },
            });
            const data = await response.json().catch(function () { return null; });

            if (response.status === 401 && data && data.redirect) {
                window.location.href = data.redirect;
                return;
            }

            if (response.ok && data && data.success) {
                window.location.href = data.redirect || window.location.href;
                return;
            }

            if (data && data.errors) {
                form.classList.remove("was-validated");
                for (const field in data.errors) {
                    const msg = data.errors[field];
                    if (field === "form") {
                        if (globalErr) {
                            globalErr.textContent = msg;
                            globalErr.classList.remove("d-none");
                        }
                    } else if (field === "chief_ids") {
                        const picker = form.querySelector("[data-chief-picker]");
                        if (picker) {
                            picker.classList.add("is-invalid");
                            const feedback = picker.querySelector(".invalid-feedback");
                            if (feedback) {
                                feedback.textContent = msg;
                                feedback.classList.add("d-block");
                            }
                        }
                    } else {
                        const input = form.querySelector('[name="' + field + '"]');
                        if (input) {
                            input.classList.add("is-invalid");
                            const col = input.closest(".col-md-6, .col-12");
                            const feedback = col ? col.querySelector(".invalid-feedback") : null;
                            if (feedback) {
                                feedback.textContent = msg;
                                feedback.classList.add("d-block");
                            }
                        }
                    }
                }
                const firstErr = form.querySelector(".is-invalid");
                if (firstErr) firstErr.focus();
            } else if (globalErr) {
                globalErr.textContent = "Ocurrió un error al procesar el formulario.";
                globalErr.classList.remove("d-none");
            }
        } catch (err) {
            if (globalErr) {
                globalErr.textContent = "Error de conexión. Intente nuevamente.";
                globalErr.classList.remove("d-none");
            }
        } finally {
            if (submitBtn) submitBtn.disabled = false;
        }
    });
})();
