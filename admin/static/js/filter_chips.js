/**
 * Quita un filtro activo: vacía el campo indicado por data-clear-target
 * y reenvía el formulario que lo contiene.
 *
 * Uso:
 *   <button type="button" class="btn-close" data-clear-target="filter-dni"
 *           aria-label="Quitar filtro DNI"></button>
 */
(function () {
    document.addEventListener("DOMContentLoaded", function () {
        document.querySelectorAll("[data-clear-target]").forEach(function (btn) {
            btn.addEventListener("click", function () {
                const targetId = this.getAttribute("data-clear-target");
                const input = targetId ? document.getElementById(targetId) : null;
                if (!input) {
                    return;
                }
                input.value = "";
                const form = input.closest("form");
                if (form) {
                    form.submit();
                }
            });
        });
    });
})();
