/**
 * Manejo de formularios de personal (tanto en modales como en páginas completas).
 * Sincroniza el campo sector (obligatorio para Personal Fijo, opcional para Residente)
 * y gestiona el envío asíncrono en modales para evitar salir a /edit si hay errores.
 */
(function () {
    function syncSector(form) {
        if (!form) return;
        const typeSelect = form.querySelector(".personnel-type-select");
        const sectorField = form.querySelector(".sector-field-wrapper");
        const sectorSelect = form.querySelector(".sector-select");
        const sectorStar = form.querySelector(".sector-required-star");
        const sectorHelp = form.querySelector(".sector-help-text");

        if (!typeSelect || !sectorSelect) return;

        const residenteTypeId = sectorField ? sectorField.dataset.residenteTypeId : "";
        const selectedOption = typeSelect.options[typeSelect.selectedIndex];
        const selectedText = selectedOption ? selectedOption.text.trim().toLowerCase() : "";
        const isResidente = (selectedOption && selectedOption.dataset.isResidente === "true")
            || (residenteTypeId && typeSelect.value === String(residenteTypeId))
            || selectedText === "residente";

        if (isResidente) {
            sectorSelect.required = false;
            sectorSelect.disabled = false;
            sectorSelect.classList.remove("is-invalid");
            if (sectorStar) sectorStar.style.display = "none";
            if (sectorHelp) sectorHelp.textContent = "";
            if (sectorField) sectorField.style.opacity = "1";
        } else if (typeSelect.value) {
            sectorSelect.disabled = false;
            sectorSelect.required = true;
            if (sectorStar) sectorStar.style.display = "inline";
            if (sectorHelp) sectorHelp.textContent = "Obligatorio para Personal Fijo.";
            if (sectorField) sectorField.style.opacity = "1";
        } else {
            sectorSelect.disabled = false;
            sectorSelect.required = false;
            if (sectorStar) sectorStar.style.display = "none";
            if (sectorHelp) sectorHelp.textContent = "Obligatorio para Personal Fijo.";
            if (sectorField) sectorField.style.opacity = "1";
        }
    }

    function initAll() {
        document.querySelectorAll("form").forEach(function (form) {
            if (form.querySelector(".personnel-type-select")) {
                syncSector(form);
            }
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initAll);
    } else {
        initAll();
    }

    document.addEventListener("change", function (event) {
        if (event.target && event.target.classList.contains("personnel-type-select")) {
            const form = event.target.closest("form");
            if (form) syncSector(form);
        }
    });

    document.addEventListener("show.bs.modal", function (event) {
        const modal = event.target;
        const form = modal.querySelector("form");
        if (form && form.querySelector(".personnel-type-select")) {
            syncSector(form);
        }
    });

    document.addEventListener("hidden.bs.modal", function (event) {
        const modal = event.target;
        const form = modal.querySelector("form");
        if (form) {
            form.classList.remove("was-validated");
            form.querySelectorAll(".is-invalid").forEach(function (el) {
                el.classList.remove("is-invalid");
            });
            const globalErr = form.querySelector(".form-global-error");
            if (globalErr) {
                globalErr.classList.add("d-none");
                globalErr.textContent = "";
            }
        }
    });

    document.addEventListener("input", function (event) {
        if (event.target && event.target.classList.contains("is-invalid")) {
            event.target.classList.remove("is-invalid");
        }
    });

    document.addEventListener("submit", async function (event) {
        const form = event.target;
        if (!(form instanceof HTMLFormElement)) return;

        const hasPersonnelFields = form.querySelector(".personnel-type-select") !== null;
        if (!hasPersonnelFields) return;

        const modal = form.closest(".modal");
        if (!modal) {
            syncSector(form);
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
                form.classList.add("was-validated");
            }
            return;
        }

        // En modal: interceptamos SIEMPRE con preventDefault para evitar redirigir a /edit
        event.preventDefault();
        event.stopPropagation();

        syncSector(form);

        form.querySelectorAll(".is-invalid").forEach(function (el) {
            el.classList.remove("is-invalid");
        });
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
        const originalBtnContent = submitBtn ? submitBtn.innerHTML : "";
        if (submitBtn) {
            submitBtn.disabled = true;
        }

        try {
            const formData = new FormData(form);
            const response = await fetch(form.action, {
                method: "POST",
                body: formData,
                headers: {
                    "Accept": "application/json"
                }
            });

            const data = await response.json().catch(function () { return null; });

            if (response.status === 401 && data && data.redirect) {
                window.location.href = data.redirect;
                return;
            }

            if (response.ok && data && data.success) {
                if (data.redirect) {
                    window.location.href = data.redirect;
                } else {
                    window.location.reload();
                }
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
                    } else {
                        const input = form.querySelector('[name="' + field + '"]');
                        if (input) {
                            input.classList.add("is-invalid");
                            const col = input.closest(".col-md-6");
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
            } else {
                if (globalErr) {
                    globalErr.textContent = "Ocurrió un error al procesar el formulario.";
                    globalErr.classList.remove("d-none");
                }
            }
        } catch (err) {
            if (globalErr) {
                globalErr.textContent = "Error de conexión. Intente nuevamente.";
                globalErr.classList.remove("d-none");
            }
        } finally {
            if (submitBtn) {
                submitBtn.disabled = false;
                submitBtn.innerHTML = originalBtnContent;
            }
        }
    });
})();

