// Estimación de condición Regular / Excepción en el cliente.
// Según el enunciado: las solicitudes se consideran regulares en el orden en que
// fueron incorporadas al pedido, hasta completar el cupo del sector para esa comida.
// Las siguientes quedan como Excepción.
// Nota: La condición definitiva la calcula el backend al registrar el pedido.

/**
 * Calcula qué personas quedan como Regular y cuáles como Excepción para cada comida.
 *
 * @param {Object} mealData - Objeto { [mealTypeId]: [personId1, personId2, ...] } ordenado
 * @param {Array} quotas - Lista de cupos del sector [{ meal_type_id, amount }, ...]
 * @returns {Object} Mapa { [mealTypeId]: { regulars: Set(personIds), exceptions: Set(personIds), total, quota } }
 */
export function estimateQuotaConditions(mealData, quotas = []) {
  const quotaMap = {};
  for (const q of quotas) {
    quotaMap[q.meal_type_id] = q.amount;
  }

  const result = {};

  for (const [mealTypeIdStr, personIds] of Object.entries(mealData)) {
    const mealTypeId = Number(mealTypeIdStr);
    const amountLimit = quotaMap[mealTypeId] !== undefined ? quotaMap[mealTypeId] : 0;

    const regulars = new Set();
    const exceptions = new Set();

    (personIds || []).forEach((personId, index) => {
      if (index < amountLimit) {
        regulars.add(personId);
      } else {
        exceptions.add(personId);
      }
    });

    result[mealTypeId] = {
      regulars,
      exceptions,
      total: (personIds || []).length,
      quota: amountLimit,
      isExceeded: (personIds || []).length > amountLimit,
    };
  }

  return result;
}

/**
 * Cuenta cuántas viandas seleccionadas hay en total desglosadas por tipo de menú.
 * Cada vianda seleccionada (checkbox) toma el tipo de menú de la ficha de la persona.
 *
 * @param {Object} selectedMeals - { [mealTypeId]: [personId1, ...] }
 * @param {Array} personnelList - Lista de personas con su menu_type
 * @returns {Object} Mapa { 'General': count, 'Vegetariano': count, ... }
 */
export function estimateMenuCounts(selectedMeals = {}, personnelList = []) {
  const byId = Object.fromEntries((personnelList || []).map((p) => [p.id, p]));
  const counts = {};
  for (const personIds of Object.values(selectedMeals || {})) {
    for (const id of personIds || []) {
      const person = byId[id];
      const menuName = person?.menu_type?.name || 'General';
      counts[menuName] = (counts[menuName] || 0) + 1;
    }
  }
  return counts;
}
