// Punto de entrada del portal. Crea la aplicación Vue, instala el router
// y la monta en el elemento #app de index.html.

import { createApp } from 'vue';
import App from './App.vue';
import router from './router';

const app = createApp(App);

// El router se instala antes de montar para que RouterView resuelva la URL.
app.use(router);
app.mount('#app');
