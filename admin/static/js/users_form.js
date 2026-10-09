/**
 * Muestra u oculta el select de sector según el rol Jefe de Servicio.
 * jefeRoleId viene del servidor (id del rol en la BD).
 */
function initUsersForm(options) {
    const jefeRoleId = options && options.jefeRoleId != null
        ? String(options.jefeRoleId)
        : null;
    const roleSelect = document.getElementById("role_id");
    const sectorField = document.getElementById("sector-field");
    const sectorSelect = document.getElementById("sector_id");

    if (!roleSelect || !sectorField || !sectorSelect) {
        return;
    }

    function syncSectorVisibility() {
        const isJefe = jefeRoleId !== null && roleSelect.value === jefeRoleId;
        sectorField.hidden = !isJefe;
        if (!isJefe) {
            sectorSelect.value = "";
        }
        sectorSelect.required = isJefe;
    }

    roleSelect.addEventListener("change", syncSectorVisibility);
    syncSectorVisibility();
}
