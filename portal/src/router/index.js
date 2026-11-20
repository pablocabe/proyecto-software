// Mapa de URLs del portal. Asocia cada ruta con la vista que debe
// mostrarse, sin recargar la página.

import { createRouter, createWebHistory } from 'vue-router';
import {
  ROLE_ALIMENTACION,
  ROLE_COMEDOR,
  ROLE_JEFE,
  homeRouteName,
  roleAllowed,
} from '../utils/roles.js';
import { ApiError, readAccessToken } from '../services/api.js';
import { useSessionStore } from '../stores/session';
import HomeView from '../views/HomeView.vue';

const routes = [
  {
    path: '/pedidos',
    name: 'jefe-pedidos',
    component: () => import('../views/pedidos/PedidoCargaView.vue'),
    meta: {
      layout: 'app',
      roles: [ROLE_JEFE],
      title: 'Pedidos',
      navLabel: 'Pedidos',
      navOrder: 1,
    },
  },

  {
    path: '/pedidos/historial',
    name: 'jefe-historial',
    component: () => import('../views/pedidos/PedidoHistorialView.vue'),
    meta: {
      layout: 'app',
      roles: [ROLE_JEFE],
      title: 'Historial',
      navLabel: 'Historial',
      navOrder: 2,
    },
  },

  {
    path: '/autorizaciones',
    name: 'alimentacion-autorizaciones',
    component: () => import('../views/authorizations/AuthorizationsView.vue'),
    meta: {
      layout: 'app',
      roles: [ROLE_ALIMENTACION],
      title: 'Autorizaciones',
      navLabel: 'Autorizaciones',
      navOrder: 1,
    },
  },

  {
    path: '/cupos',
    name: 'alimentacion-cupos',
    component: () => import('../views/quotas/QuotasView.vue'),
    meta: {
      layout: 'app',
      roles: [ROLE_ALIMENTACION],
      title: 'Cupos',
      navLabel: 'Cupos',
      navOrder: 2,
    },
  },

  {
    path: '/reportes',
    name: 'alimentacion-reportes',
    component: () => import('../views/reportes/ReportesView.vue'),
    meta: {
      layout: 'app',
      roles: [ROLE_ALIMENTACION],
      title: 'Reportes',
      navLabel: 'Reportes',
      navOrder: 3,
    },
  },

  {
    path: '/comedor',
    name: 'comedor-kiosco',
    component: () => import('../views/kiosco/KioskView.vue'),
    meta: {
      layout: 'kiosk',
      roles: [ROLE_COMEDOR],
      title: 'Comedor',
    },
  },

  {
    path: '/acceso-denegado',
    name: 'forbidden',
    component: () => import('../views/ForbiddenView.vue'),
  },
];

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [{ path: '/', name: 'login', component: HomeView }, ...routes],
});

router.beforeEach(async (to) => {
  const session = useSessionStore();
  let blockedByMaintenance = false;

  if (!session.user && readAccessToken() !== null) {
    try {
      await session.restore();
    } catch (error) {
      // 503: mantenimiento. El token sigue; no es sesión inválida.
      // 401: restore ya hizo clearLocal. Red/5xx: token sigue, sin user.
      if (error instanceof ApiError && error.status === 503) {
        blockedByMaintenance = true;
      }
    }
  }

  const isAuthenticated = !!session.user;
  const isPublic = to.name === 'login';

  // Si es pública y hay sesión, redirige al home de su rol
  if (isPublic && isAuthenticated) {
    const home = homeRouteName(session.user.role);
    if (home) return { name: home };
  }

  // Sin sesión en ruta privada → login. Si /me falló por 503, el token sigue:
  // no mandar al login (App muestra MaintenanceView; al salir restore recupera el user).
  if (!isPublic && !isAuthenticated) {
    if (blockedByMaintenance) {
      return;
    }
    return { name: 'login', query: { redirect: to.fullPath } };
  }

  // Si hay sesión pero el rol no está en meta.roles, deniega acceso
  if (
    !isPublic &&
    isAuthenticated &&
    to.meta.roles &&
    !roleAllowed(to.meta.roles, session.user.role)
  ) {
    return { name: 'forbidden' };
  }
});

export default router;
