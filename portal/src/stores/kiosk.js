import { defineStore } from 'pinia';
import { ref } from 'vue';
import { searchAuthorizedMeals } from '../services/authorizedMeals';
import { createDelivery } from '../services/deliveries';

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

  async function searchByDni(dni) {
    try {
      const response = await searchAuthorizedMeals({ dni: dni });
      const viandas = response.data;

      // 1. FILTRO MAGICO: Nos quedamos SOLO con las que NO están entregadas
      const viandasPendientes = viandas.filter((v) => v.is_delivered === false);

      // Validamos contra las pendientes
      if (!viandasPendientes || viandasPendientes.length === 0) {
        setErrorMessage('El DNI no tiene viandas pendientes para hoy (o ya retiró todo).');
        return;
      }

      // 2. ARREGLO DE LAS 4 COMIDAS:
      // Copiamos la primera vianda para mantener los datos de la persona intactos,
      // pero le inyectamos TODAS las viandas juntas en una propiedad nueva llamada "lista_viandas".
      currentPerson.value = {
        ...viandasPendientes[0],
        lista_viandas: viandasPendientes, // <- ¡Acá viajan el desayuno, almuerzo, merienda y cena juntos!
      };

      step.value = 'review';
    } catch (error) {
      console.error('Error al conectar con Flask:', error);
      if (error.response && error.response.status === 403) {
        setErrorMessage('Error 403: No tenés permisos para esta acción.');
      } else {
        setErrorMessage('Error de servidor al buscar el DNI.');
      }
    }
  }

  // --- BÚSQUEDA REAL POR NOMBRE O SECTOR ---
  async function searchByQuery(queryType, queryValue) {
    try {
      const params = {};
      if (queryType === 'nombre' || queryType === 'name') {
        params.nombre = queryValue;
      } else if (queryType === 'sector') {
        params.sector_id = queryValue;
      }

      const response = await searchAuthorizedMeals(params);
      const viandas = response.data;

      // Aplicamos el mismo filtro mágico acá
      const viandasPendientes = viandas.filter((v) => v.is_delivered === false);

      console.log('DATOS DE LA VIANDA PENDIENTES:', viandasPendientes);

      if (!viandasPendientes || viandasPendientes.length === 0) {
        setErrorMessage(`No se encontraron viandas pendientes para este ${queryType}.`);
        return;
      }

      searchResults.value = viandasPendientes;
      step.value = 'results';
    } catch (error) {
      console.error(`Error al buscar por ${queryType}:`, error);
      setErrorMessage('Error al buscar en el servidor.');
    }
  }
  // --- SELECCIONAR PERSONA DE LA LISTA ---
  function selectPersonFromResult(person) {
    currentPerson.value = person;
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

    // ==========================================
    // 🎉 SOLO LLEGA ACÁ SI FLASK DIJO "TODO OK" (200 o 201)
    // ==========================================
    isSubmitting.value = false;
    step.value = 'success';

    setTimeout(() => {
      if (step.value === 'success') reset();
    }, 3000);
  }
  // ==========================================
  // --- NUEVO: HEALTH POLLING (Paso 8) ---
  // ==========================================
  let healthInterval = null;

  async function checkApiHealth() {
    try {
      // ACÁ IRÍA TU LLAMADA REAL:
      // await checkHealth(); // de src/services/health.js
      // Mantenemos simulado que responde bien:
      // apiOnline.value = true;
    } catch (error) {
      console.error('El servidor no responde:', error);
      // apiOnline.value = false;
    }
  }

  function startHealthPolling() {
    if (healthInterval) clearInterval(healthInterval);
    checkApiHealth(); // Chequeo inicial
    healthInterval = setInterval(checkApiHealth, 30000); // Repite cada 30 segundos
  }

  // TRUCO PARA PROBAR EL BANNER ROJO SIN APAGAR FLASK
  function toggleApiStatusMock() {
    apiOnline.value = !apiOnline.value;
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
    errorMessage, // <-- AGREGADO ACÁ
    setStep,
    setMeal,
    reset,
    searchByDni,
    searchByQuery,
    selectPersonFromResult,
    confirmDelivery,
    startHealthPolling,
    toggleApiStatusMock,
    setErrorMessage, // <-- Y ACÁ
  };
});
