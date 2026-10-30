// Mapa de URLs del portal. Asocia cada ruta con la vista que debe
// mostrarse, sin recargar la página.

import { createRouter, createWebHistory } from 'vue-router';
import HomeView from '../views/HomeView.vue';

const router = createRouter({
  // Historial del navegador. BASE_URL es el prefijo configurado en Vite.
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    // Formulario de ingreso. name permite navegar sin escribir la URL.
    { path: '/', name: 'login', component: HomeView },
  ],
});

export default router;
