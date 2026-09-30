/*
 * Gestiona el tema (claro/oscuro) de la aplicación.
 * El tema se guarda en el localStorage del navegador.
 * El tema se aplica a la página y a los componentes de Bootstrap.
 */

(function () {
    const storageKey = "admin-theme";
    const root = document.documentElement;

    function applyTheme(theme) {
        const next = theme === "dark" ? "dark" : "light";
        root.setAttribute("data-theme", next);
        root.setAttribute("data-bs-theme", next);
        try {
            localStorage.setItem(storageKey, next);
        } catch (error) {
            // localStorage puede fallar en modo privado; el tema de la sesión igual aplica.
        }
    }

    function currentTheme() {
        return root.getAttribute("data-theme") === "dark" ? "dark" : "light";
    }

    const toggle = document.getElementById("theme-toggle");
    if (!toggle) {
        return;
    }

    toggle.addEventListener("click", function () {
        applyTheme(currentTheme() === "dark" ? "light" : "dark");
    });
})();
