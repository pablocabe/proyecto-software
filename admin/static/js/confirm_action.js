/**
 * Reemplaza window.confirm en formularios con data-confirm.
 *
 * Uso:
 *   <form method="post" action="..." data-confirm="¿Seguro?"
 *         data-confirm-title="Eliminar" data-confirm-btn="Eliminar">
 *     <button type="submit">Eliminar</button>
 *   </form>
 */
(function () {
    const modalEl = document.getElementById("confirmActionModal");
    if (!modalEl || typeof bootstrap === "undefined") {
        return;
    }

    const modal = bootstrap.Modal.getOrCreateInstance(modalEl);
    const titleEl = modalEl.querySelector("[data-confirm-title]");
    const bodyEl = modalEl.querySelector("[data-confirm-body]");
    const acceptBtn = modalEl.querySelector("[data-confirm-accept]");
    let pendingForm = null;

    document.addEventListener("submit", function (event) {
        const form = event.target;
        if (!(form instanceof HTMLFormElement)) {
            return;
        }
        if (!form.hasAttribute("data-confirm")) {
            return;
        }
        if (form.dataset.confirmAccepted === "1") {
            delete form.dataset.confirmAccepted;
            return;
        }

        event.preventDefault();
        pendingForm = form;

        if (titleEl) {
            titleEl.textContent =
                form.getAttribute("data-confirm-title") || "Confirmar acción";
        }
        if (bodyEl) {
            bodyEl.textContent =
                form.getAttribute("data-confirm") || "¿Confirmás esta acción?";
        }
        if (acceptBtn) {
            acceptBtn.textContent =
                form.getAttribute("data-confirm-btn") || "Confirmar";
        }

        modal.show();
    });

    if (acceptBtn) {
        acceptBtn.addEventListener("click", function () {
            if (!pendingForm) {
                return;
            }
            const form = pendingForm;
            pendingForm = null;
            form.dataset.confirmAccepted = "1";
            modal.hide();
            if (typeof form.requestSubmit === "function") {
                form.requestSubmit();
            } else {
                form.submit();
            }
        });
    }

    modalEl.addEventListener("hidden.bs.modal", function () {
        pendingForm = null;
    });
})();
