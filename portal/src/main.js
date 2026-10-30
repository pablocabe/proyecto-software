// Punto de entrada del portal. Crea la aplicación Vue, instala Pinia y el
// router, y la monta en el elemento #app de index.html.

import { createApp } from 'vue';
import { createPinia } from 'pinia';
import App from './App.vue';
import router from './router';

const app = createApp(App);

// Pinia queda disponible para los stores.
// El router se instala antes de montar para que RouterView resuelva la URL.
app.use(createPinia());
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
