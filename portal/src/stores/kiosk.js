import { defineStore } from 'pinia';
import { computed, ref } from 'vue';
import { searchAllAuthorizedMeals, searchAuthorizedMeals } from '../services/authorizedMeals';
import { createDelivery } from '../services/deliveries';
import { checkHealth } from '../services/health.js';
import { getTodayApiDate } from '../utils/dates.js';
import { messageForApiError } from '../utils/httpErrors.js';
import { isValidDni } from '../utils/personnelValidation.js';

export const useKioskStore = defineStore('kiosk', () => {
  const step = ref('search');
  const mealInProgressId = ref(null);
  const manualMealOverride = ref(false);
  // Ítems: { request_detail_id, mealName, menuType, personName, personnelId }
  const cart = ref([]);
  const pickup = ref({ mode: 'included', personId: null, dni: '', name: '' });
  const apiOnline = ref(true);

  const currentPerson = ref(null);
  const isSubmitting = ref(false);
  const searchResults = ref([]);
  const errorMessage = ref(null);
  let errorTimer = null;

  const cartPeople = computed(() => {
    const map = new Map();
    for (const item of cart.value) {
      if (item.personnelId == null || map.has(item.personnelId)) continue;
      map.set(item.personnelId, { id: item.personnelId, name: item.personName });
    }
    return [...map.values()];
  });

  function setErrorMessage(msg, durationMs = 3500) {
    errorMessage.value = msg;
    if (errorTimer) clearTimeout(errorTimer);
    errorTimer = setTimeout(() => {
      errorMessage.value = null;
      errorTimer = null;
    }, durationMs);
  }

  // 409: Conflicto por comida ya entregada. Saca ese ítem del carrito y agrega el nombre de comida.
  function handleDeliveryConflict(error) {
    let msg = messageForApiError(error, 'Esa vianda ya fue entregada.');

    // 1. Extraer ID estructurado desde fields (API REST estándar del proyecto)
    let rid = null;
    const fieldId = error?.fields?.request_detail_id;
    if (Array.isArray(fieldId) && fieldId.length > 0) {
      rid = Number(fieldId[0]);
    } else if (typeof fieldId === 'number' || typeof fieldId === 'string') {
      rid = Number(fieldId);
    }

    // 2. Fallback regex en caso de mensajes históricos
    if (rid == null) {
      const match = msg.match(/solicitud\s*#(\d+)/i);
      if (match) {
        rid = Number(match[1]);
      }
    }

    if (rid != null) {
      const item = cart.value.find((entry) => entry.request_detail_id === rid);
      if (item) {
        cart.value = cart.value.filter((entry) => entry.request_detail_id !== rid);
        if (!msg.includes(item.mealName)) {
          msg = `${msg} (${item.mealName})`;
        }
      }
    }
    setErrorMessage(msg, 8000);
  }

  function setStep(newStep) {
    step.value = newStep;
  }

  function setMeal(mealId, manual = true) {
    mealInProgressId.value = mealId;
    manualMealOverride.value = manual;
  }

  function reset() {
    step.value = 'search';
    mealInProgressId.value = null;
    manualMealOverride.value = false;
    cart.value = [];
    pickup.value = { mode: 'included', personId: null, dni: '', name: '' };
    currentPerson.value = null;
    searchResults.value = [];
    isSubmitting.value = false;
    errorMessage.value = null;
    if (errorTimer) {
      clearTimeout(errorTimer);
      errorTimer = null;
    }
  }

  // La API devuelve una fila por vianda; la UI necesita una fila por persona.
  function groupByPerson(viandas) {
    const map = new Map();
    for (const v of viandas) {
      const pid = v.personnel?.id ?? v.personnel_id;
      if (pid == null) continue;
      if (!map.has(pid)) {
        map.set(pid, { ...v, lista_viandas: [] });
      }
      map.get(pid).lista_viandas.push(v);
    }
    return [...map.values()];
  }

  // Trae el día completo (pendientes + entregadas). Filtramos en cliente
  // quién aún tiene algo pendiente; lista_viandas queda completa para el review.
  function peopleWithPending(viandas) {
    return groupByPerson(viandas || []).filter((p) =>
      (p.lista_viandas || []).some((v) => v.is_delivered === false),
    );
  }

  async function searchByDni(dni) {
    try {
      const response = await searchAuthorizedMeals({
        dni,
        date: getTodayApiDate(),
      });
      const people = peopleWithPending(response.data);

      if (people.length === 0) {
        setErrorMessage('El DNI no tiene viandas pendientes para hoy (o ya retiró todo).');
        return;
      }

      if (people.length === 1) {
        currentPerson.value = people[0];
        step.value = 'review';
        return;
      }

      searchResults.value = people;
      step.value = 'results';
    } catch (error) {
      console.error('Error al conectar con Flask:', error);
      setErrorMessage(messageForApiError(error, 'Error de servidor al buscar el DNI.'));
    }
  }

  async function searchByQuery(queryType, queryValue) {
    try {
      const params = { date: getTodayApiDate() };
      if (queryType === 'nombre' || queryType === 'name') {
        params.nombre = queryValue;
      } else if (queryType === 'sector') {
        params.sector_id = queryValue;
      }

      // Nombre/sector pueden superar una página (~25 viandas); DNI no.
      const people = peopleWithPending(await searchAllAuthorizedMeals(params));

      if (people.length === 0) {
        setErrorMessage(`No se encontraron viandas pendientes para este ${queryType}.`);
        return;
      }

      searchResults.value = people;
      step.value = 'results';
    } catch (error) {
      console.error(`Error al buscar por ${queryType}:`, error);
      setErrorMessage(messageForApiError(error, 'Error al buscar en el servidor.'));
    }
  }

  function selectPersonFromResult(person) {
    if (!(person?.lista_viandas || []).some((v) => v.is_delivered === false)) {
      setErrorMessage('No hay viandas pendientes para esa persona.');
      return;
    }
    currentPerson.value = person;
    step.value = 'review';
  }

  async function confirmDelivery() {
    if (!apiOnline.value) {
      setErrorMessage('Sin conexión con el servidor. No se puede registrar la entrega.');
      return;
    }

    isSubmitting.value = true;

    try {
      const ids = cart.value.map((item) => item.request_detail_id).filter(Boolean);

      if (ids.length === 0) {
        setErrorMessage('Seleccioná al menos una vianda para entregar.');
        isSubmitting.value = false;
        return;
      }

      const payload = { request_detail_ids: ids };
      if (pickup.value.mode === 'third') {
        const thirdPartyDni = String(pickup.value.dni || '').trim();
        const thirdPartyName = String(pickup.value.name || '').trim();
        if (!isValidDni(thirdPartyDni) || !thirdPartyName) {
          setErrorMessage('Ingresá el nombre y un DNI válido de 7 u 8 dígitos para quien retira.');
          isSubmitting.value = false;
          return;
        }
        payload.pickup_dni = thirdPartyDni;
        payload.pickup_person = thirdPartyName;
      } else {
        // Una sola persona en el carrito → titular implícito si no eligieron otra.
        const personId =
          pickup.value.personId || (cartPeople.value.length === 1 ? cartPeople.value[0].id : null);
        if (!personId) {
          setErrorMessage('Elegí quién retira las viandas.');
          isSubmitting.value = false;
          return;
        }
        payload.pickup_person_id = personId;
      }

      await createDelivery(payload);
    } catch (e) {
      console.error('Falló el registro de entrega:', e);
      if (e?.status === 409) handleDeliveryConflict(e);
      else setErrorMessage(messageForApiError(e, 'No se pudo registrar la entrega.'));
      isSubmitting.value = false;
      return;
    }

    isSubmitting.value = false;
    step.value = 'success';

    setTimeout(() => {
      if (step.value === 'success') reset();
    }, 3000);
  }

  const HEALTH_POLL_MS = 30000;
  let healthInterval = null;

  // checkHealth usa fetch crudo: no abre mantenimiento ni cierra sesión.
  async function checkApiHealth() {
    apiOnline.value = await checkHealth();
  }

  function startHealthPolling() {
    if (healthInterval) clearInterval(healthInterval);
    checkApiHealth();
    healthInterval = setInterval(checkApiHealth, HEALTH_POLL_MS);
  }

  function stopHealthPolling() {
    if (healthInterval) {
      clearInterval(healthInterval);
      healthInterval = null;
    }
  }

  return {
    step,
    mealInProgressId,
    manualMealOverride,
    cart,
    cartPeople,
    pickup,
    apiOnline,
    currentPerson,
    isSubmitting,
    searchResults,
    errorMessage,
    setStep,
    setMeal,
    reset,
    searchByDni,
    searchByQuery,
    selectPersonFromResult,
    confirmDelivery,
    startHealthPolling,
    stopHealthPolling,
    setErrorMessage,
  };
});
