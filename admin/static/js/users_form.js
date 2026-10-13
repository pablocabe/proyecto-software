/**
 * Formularios de usuarios (página completa y modales).
 * Sincroniza sector según rol Jefe de Servicio, compara contraseñas
 * y valida edición en modal sin salir a /edit.
 */
(function () {
    const CONFIRM_DEFAULT_MSG = "Confirmá la contraseña.";
    const CONFIRM_MISMATCH_MSG = "Las contraseñas no coinciden.";

    function syncSector(form) {
        if (!form) return;
        const roleSelect = form.querySelector(".role-select");
        const sectorField = form.querySelector(".sector-field-wrapper");
        const sectorSelect = form.querySelector(".sector-select");
        const sectorStar = form.querySelector(".sector-required-star");
        if (!roleSelect || !sectorField || !sectorSelect) return;

        const jefeRoleId = form.dataset.jefeRoleId || "";
        const isJefe = jefeRoleId !== "" && roleSelect.value === String(jefeRoleId);

        sectorField.hidden = !isJefe;
        if (!isJefe) {
            sectorSelect.value = "";
            sectorSelect.required = false;
            if (sectorStar) sectorStar.style.display = "none";
        } else {
            sectorSelect.required = true;
            if (sectorStar) sectorStar.style.display = "inline";
        }
    }

    /**
     * En create ambos son required. En edit pueden quedar vacíos (no cambiar).
     * Si alguno tiene valor, tienen que coincidir.
     */
    function syncPasswordMatch(form) {
        if (!form) return;
        const password = form.querySelector('[name="password"]');
        const confirm = form.querySelector('[name="confirm_password"]');
        if (!password || !confirm) return;

        const eitherFilled = password.value !== "" || confirm.value !== "";
        const mismatch = eitherFilled && password.value !== confirm.value;
        confirm.setCustomValidity(mismatch ? CONFIRM_MISMATCH_MSG : "");

        const col = confirm.closest(".col-md-6");
        const feedback = col ? col.querySelector(".invalid-feedback") : null;
        if (feedback) {
            feedback.textContent = mismatch ? CONFIRM_MISMATCH_MSG : CONFIRM_DEFAULT_MSG;
        }
    }

    function initAll() {
        document.querySelectorAll("form.user-form").forEach(function (form) {
            syncSector(form);
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initAll);
    } else {
        initAll();
    }

    document.addEventListener("change", function (event) {
        if (event.target && event.target.classList.contains("role-select")) {
            const form = event.target.closest("form.user-form");
            if (form) syncSector(form);
        }
    });

    document.addEventListener("show.bs.modal", function (event) {
        const modal = event.target;
        const form = modal.querySelector("form.user-form");
        if (form) syncSector(form);
    });

    document.addEventListener("hidden.bs.modal", function (event) {
        const modal = event.target;
        const form = modal.querySelector("form.user-form");
        if (!form) return;
        form.classList.remove("was-validated");
        form.querySelectorAll(".is-invalid").forEach(function (el) {
            el.classList.remove("is-invalid");
        });
        const confirm = form.querySelector('[name="confirm_password"]');
        if (confirm) {
            confirm.setCustomValidity("");
            const col = confirm.closest(".col-md-6");
            const feedback = col ? col.querySelector(".invalid-feedback") : null;
            if (feedback) feedback.textContent = CONFIRM_DEFAULT_MSG;
        }
        const globalErr = form.querySelector(".form-global-error");
        if (globalErr) {
            globalErr.classList.add("d-none");
            globalErr.textContent = "";
        }
    });

    document.addEventListener("input", function (event) {
        const el = event.target;
        if (!el) return;
        if (el.classList.contains("is-invalid")) {
            el.classList.remove("is-invalid");
        }
        if (el.name === "password" || el.name === "confirm_password") {
            const form = el.closest("form.user-form");
            if (form) syncPasswordMatch(form);
        }
    });

    document.addEventListener("submit", async function (event) {
        const form = event.target;
        if (!(form instanceof HTMLFormElement) || !form.classList.contains("user-form")) return;

        const modal = form.closest(".modal");
        if (!modal) {
            syncSector(form);
            syncPasswordMatch(form);
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
                form.classList.add("was-validated");
            }
            return;
        }

        event.preventDefault();
        event.stopPropagation();
        syncSector(form);
        syncPasswordMatch(form);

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
