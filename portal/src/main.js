// Punto de entrada del portal. Crea la aplicación Vue, instala Pinia y el
// router, y la monta en el elemento #app de index.html.

import { createApp } from 'vue';
import { createPinia } from 'pinia';
import App from './App.vue';
import router from './router';
import { setUnauthorizedHandler } from './services/api.js';
import { useSessionStore } from './stores/session.js';
// Bootstrap primero; theme.css lo pisa con la paleta del admin (igual que layout.html).
// El bundle JS abre el offcanvas del menú y el desplegable (data-bs-toggle).
import 'bootstrap/dist/css/bootstrap.min.css';
import 'bootstrap/dist/js/bootstrap.bundle.min.js';
import './assets/theme.css';
import { vTooltip } from './directives/tooltip.js';


const app = createApp(App);
const pinia = createPinia();

// Registrar directiva global v-tooltip
app.directive('tooltip', vTooltip);

// Pinia queda disponible para los stores.
// El router se instala antes de montar para que RouterView resuelva la URL.
app.use(pinia);
app.use(router);

setUnauthorizedHandler(() => {
  const session = useSessionStore(pinia);
  const route = router.currentRoute.value;
  session.clearLocal();
  if (route.name === 'login') {
    return;
  }
  router.push({
    name: 'login',
    query: route.fullPath ? { redirect: route.fullPath } : {},
  });
});

app.mount('#app');
