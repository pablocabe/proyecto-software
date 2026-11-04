// Mapa de URLs del portal. Asocia cada ruta con la vista que debe
// mostrarse, sin recargar la pÃ¡gina.

import { createRouter, createWebHistory } from 'vue-router';
import { readAccessToken } from '../services/api.js';
import { useSessionStore } from '../stores/session';
import HomeView from '../views/HomeView.vue';

const routes = [
  {
    path: '/pedidos',
    name: 'jefe-pedidos',
    component: () => import('../views/pedidos/PedidoCargaView.vue'),
    meta: {
      layout: 'app',
      roles: ['Jefe de Servicio'],
      title: 'Pedidos',
      navLabel: 'Pedidos',
    },
  },

  {
    path: '/pedidos/historial',
    name: 'jefe-historial',
    component: () => import('../views/stubs/OrderHistoryStub.vue'),
    meta: {
      layout: 'app',
      roles: ['Jefe de Servicio'],
      title: 'Historial',
      navLabel: 'Historial',
    },
  },

  {
    path: '/autorizaciones',
    name: 'alimentacion-autorizaciones',
    component: () => import('../views/stubs/AuthPendingStub.vue'),
    meta: {
      layout: 'app',
      roles: ['Servicio de AlimentaciÃ³n'],
      title: 'Autorizaciones',
      navLabel: 'Autorizaciones',
    },
  },

  {
    path: '/cupos',
    name: 'alimentacion-cupos',
    component: () => import('../views/stubs/QuotasStub.vue'),
    meta: {
      layout: 'app',
      roles: ['Servicio de AlimentaciÃ³n'],
      title: 'Cupos',
      navLabel: 'Cupos',
    },
  },

  {
    path: '/reportes',
    name: 'alimentacion-reportes',
    component: () => import('../views/stubs/ReportsStub.vue'),
    meta: {
      layout: 'app',
      roles: ['Servicio de AlimentaciÃ³n'],
      title: 'Reportes',
      navLabel: 'Reportes',
    },
  },

  {
    path: '/comedor',
    name: 'comedor-kiosco',
    component: () => import('../views/stubs/KioskSearchStub.vue'),
    meta: {
      layout: 'kiosk',
      roles: ['Sector Comedor'],
      title: 'Comedor',
      navLabel: 'Comedor',
    },
  },

  {
    path: '/403',
    name: 'forbidden',
    component: () => import('../views/ForbiddenView.vue'),
  },
];

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'login', component: HomeView },
    ...routes, // <-- Esto inyecta todas las rutas que definiste arriba
  ],
});

router.beforeEach(async (to, from, next) => {
  const session = useSessionStore();

  if (!session.user && readAccessToken() !== null) {
    try {
      await session.restore();
    } catch {
      // Si el token es invÃ¡lido o expirÃ³, restore limpia la sesiÃ³n local
    }
  }

  const isAuthenticated = !!session.user;
  const isPublic = to.name === 'login';

  // Si es pÃºblica y hay sesiÃ³n, redirige al home de su rol
  if (isPublic && isAuthenticated) {
    if (session.user.role === 'Jefe de Servicio') return next({ name: 'jefe-pedidos' });
    if (
      session.user.role === 'Servicio de AlimentaciÃ³n' ||
      session.user.role === 'Servicio de Alimentacion'
    ) {
      return next({ name: 'alimentacion-autorizaciones' });
    }
    if (session.user.role === 'Sector Comedor') return next({ name: 'comedor-kiosco' });
  }

  //Sino es publica y no hay sesion, manda al login con redireccion
  if (!isPublic && !isAuthenticated) {
    return next({ name: 'login', query: { redirect: to.fullPath } });
  }

  //Si hay sesiÃ³n pero el rol no esta en meta.roles, denega acceso
  if (!isPublic && isAuthenticated && to.meta.roles && !to.meta.roles.includes(session.user.role)) {
    console.error(
      `Bloqueado. La ruta pide: ${to.meta.roles}. El usuario tiene: "${session.user.role}"`,
    );
    return next({ name: 'forbidden' });
  }
  next();
});

export default router;

