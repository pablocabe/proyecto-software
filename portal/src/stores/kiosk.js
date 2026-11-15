import { defineStore } from 'pinia';
import { ref } from 'vue';
import { searchAuthorizedMeals } from '../services/authorizedMeals';
import { createDelivery } from '../services/deliveries';
import { checkHealth } from '../services/health.js';
import { getTodayApiDate } from '../utils/dates.js';

export const useKioskStore = defineStore('kiosk', () => {
  const step = ref('search');
  const mealInProgressId = ref(null);
  const manualMealOverride = ref(false);
  const cart = ref([]);
  const pickup = ref({ mode: 'included', personId: null, dni: '', name: '' });
  const apiOnline = ref(true);

  const currentPerson = ref(null);
  const currentPersonMeals = ref([]);
  const isSubmitting = ref(false);
  const searchResults = ref([]);

  function setStep(newStep) {
    step.value = newStep;
  }

  function setMeal(mealId, manual = true) {
    mealInProgressId.value = mealId;
    manualMealOverride.value = manual;
  }

  function reset() {
    step.value = 'search';
    cart.value = [];
    pickup.value = { mode: 'included', personId: null, dni: '', name: '' };
    currentPerson.value = null;
    currentPersonMeals.value = [];
    searchResults.value = [];
    isSubmitting.value = false;
  }

  // --- MANEJO DE ERRORES ---
  const errorMessage = ref(null);

  function setErrorMessage(msg) {
    errorMessage.value = msg;
    // Se borra solo a los 3.5 segundos
    setTimeout(() => {
      errorMessage.value = null;
    }, 3500);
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

  async function searchByDni(dni) {
    try {
      const response = await searchAuthorizedMeals({
        dni,
        date: getTodayApiDate(),
        pending_only: true,
      });
      const viandas = response.data || [];
      const viandasPendientes = viandas.filter((v) => v.is_delivered === false);
      const people = groupByPerson(viandasPendientes);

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
      if (error.response && error.response.status === 403) {
        setErrorMessage('Error 403: No tenés permisos para esta acción.');
      } else {
        setErrorMessage('Error de servidor al buscar el DNI.');
      }
    }
  }

  async function searchByQuery(queryType, queryValue) {
    try {
      const params = {
        date: getTodayApiDate(),
        pending_only: true,
      };
      if (queryType === 'nombre' || queryType === 'name') {
        params.nombre = queryValue;
      } else if (queryType === 'sector') {
        params.sector_id = queryValue;
      }

      const response = await searchAuthorizedMeals(params);
      const viandas = response.data || [];

      // Red de seguridad: la API ya filtra con pending_only=1
      const viandasPendientes = viandas.filter((v) => v.is_delivered === false);
      const people = groupByPerson(viandasPendientes);

      if (people.length === 0) {
        setErrorMessage(`No se encontraron viandas pendientes para este ${queryType}.`);
        return;
      }

      searchResults.value = people;
      step.value = 'results';
    } catch (error) {
      console.error(`Error al buscar por ${queryType}:`, error);
      setErrorMessage('Error al buscar en el servidor.');
    }
  }

  function selectPersonFromResult(person) {
    const lista = Array.isArray(person?.lista_viandas)
      ? person.lista_viandas
      : person
        ? [person]
        : [];
    if (lista.length === 0) {
      setErrorMessage('No hay viandas pendientes para esa persona.');
      return;
    }
    currentPerson.value = { ...person, lista_viandas: lista };
    step.value = 'review';
  }

  async function confirmDelivery() {
    isSubmitting.value = true;

    try {
      let ids = [];
      if (cart.value && cart.value.length > 0) {
        cart.value.forEach((item) => {
          const id =
            item.request_detail_id ||
            item.authorization_id ||
            item.id ||
            item.meal?.request_detail_id ||
            item.meal?.authorization_id;
          if (id) ids.push(id);
        });
      }
      if (ids.length === 0 && currentPerson.value) {
        const id =
          currentPerson.value.request_detail_id ||
          currentPerson.value.authorization_id ||
          currentPerson.value.id;
        if (id) ids.push(id);
      }

      if (ids.length === 0) {
        console.error('⛔ Sigue sin encontrar el ID.');
        isSubmitting.value = false;
        return;
      }

      const payload = { request_detail_ids: ids };
      if (pickup.value.mode === 'third') {
        const thirdPartyDni = String(pickup.value.dni || '').trim();
        const thirdPartyName = String(pickup.value.name || '').trim();
        if (!/^\d{7,8}$/.test(thirdPartyDni) || !thirdPartyName) {
          setErrorMessage('Ingresá el nombre y un DNI válido de 7 u 8 dígitos para quien retira.');
          isSubmitting.value = false;
          return;
        }
        payload.pickup_dni = thirdPartyDni;
        payload.pickup_person = thirdPartyName;
      } else if (currentPerson.value?.personnel?.id) {
        payload.pickup_person_id = currentPerson.value.personnel.id;
      }

      const dataFlask = await createDelivery(payload);

      console.log('📥 ¡Éxito real! Respuesta de Flask:', dataFlask);
      window.dispatchEvent(new CustomEvent('kiosk-delivery-created'));
    } catch (e) {
      console.error('❌ Falló la conexión con Flask:', e);
      setErrorMessage(e?.message || 'No se pudo registrar la entrega.');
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
    pickup,
    apiOnline,
    currentPerson,
    currentPersonMeals,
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
