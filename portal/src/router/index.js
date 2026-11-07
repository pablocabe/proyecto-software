// Mapa de URLs del portal. Asocia cada ruta con la vista que debe
// mostrarse, sin recargar la página.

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
    component: () => import('../views/pedidos/PedidoHistorialView.vue'),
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
    component: () => import('../views/authorizations/AuthorizationsView.vue'),
    meta: {
      layout: 'app',
      roles: ['Servicio de Alimentación'],
      title: 'Autorizaciones',
      navLabel: 'Autorizaciones',
    },
  },

  {
    path: '/cupos',
    name: 'alimentacion-cupos',
    component: () => import('../views/quotas/QuotasView.vue'),
    meta: {
      layout: 'app',
      roles: ['Servicio de Alimentación'],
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
      roles: ['Servicio de Alimentación'],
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

router.beforeEach(async (to) => {
  const session = useSessionStore();

  if (!session.user && readAccessToken() !== null) {
    try {
      await session.restore();
    } catch {
      // Si el token es inválido o expiró, restore limpia la sesión local
    }
  }

  const isAuthenticated = !!session.user;
  const isPublic = to.name === 'login';

  // Si es pública y hay sesión, redirige al home de su rol
  if (isPublic && isAuthenticated) {
    if (session.user.role === 'Jefe de Servicio') return { name: 'jefe-pedidos' };
    if (
      session.user.role === 'Servicio de Alimentación' ||
      session.user.role === 'Servicio de Alimentacion'
    ) {
      return { name: 'alimentacion-autorizaciones' };
    }
    if (session.user.role === 'Sector Comedor') return { name: 'comedor-kiosco' };
  }

  // Sino es pública y no hay sesión, manda al login con redirección
  if (!isPublic && !isAuthenticated) {
    return { name: 'login', query: { redirect: to.fullPath } };
  }

  // Si hay sesión pero el rol no está en meta.roles, deniega acceso
  if (!isPublic && isAuthenticated && to.meta.roles && !to.meta.roles.includes(session.user.role)) {
    console.error(
      `Bloqueado. La ruta pide: ${to.meta.roles}. El usuario tiene: "${session.user.role}"`,
    );
    return { name: 'forbidden' };
  }
});

export default router;
