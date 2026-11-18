<script setup>
import { computed } from 'vue';
import { useRoute } from 'vue-router';

import { ROLE_ALIMENTACION, ROLE_JEFE, roleAllowed } from '../../utils/roles.js';
import { useSessionStore } from '../../stores/session';

const route = useRoute();
const session = useSessionStore();

const menuItems = [
  { name: 'jefe-pedidos', label: 'Pedidos', roles: [ROLE_JEFE] },
  { name: 'jefe-historial', label: 'Historial', roles: [ROLE_JEFE] },
  {
    name: 'alimentacion-autorizaciones',
    label: 'Autorizaciones',
    roles: [ROLE_ALIMENTACION],
  },
  { name: 'alimentacion-cupos', label: 'Cupos', roles: [ROLE_ALIMENTACION] },
  { name: 'alimentacion-reportes', label: 'Reportes', roles: [ROLE_ALIMENTACION] },
];

const visibleItems = computed(() => {
  return menuItems.filter((item) => roleAllowed(item.roles, session.user?.role));
});
</script>

<template>
  <div
    class="offcanvas-md offcanvas-start border-end app-sidenav"
    tabindex="-1"
    id="sidebarMenu"
    style="width: 250px; min-height: 100vh"
  >
    <div class="offcanvas-header d-md-none border-bottom">
      <h5 class="offcanvas-title">Menú</h5>
      <button
        type="button"
        class="btn-close"
        data-bs-dismiss="offcanvas"
        data-bs-target="#sidebarMenu"
        aria-label="Cerrar menú"
      ></button>
    </div>
    <div class="offcanvas-body p-3">
      <nav aria-label="Menú principal" class="w-100">
        <ul class="nav nav-pills flex-column w-100">
          <li class="nav-item mb-1" v-for="item in visibleItems" :key="item.name">
            <RouterLink
              :to="{ name: item.name }"
              class="nav-link"
              active-class="active"
              :aria-current="route.name === item.name ? 'page' : undefined"
            >
              {{ item.label }}
            </RouterLink>
          </li>
        </ul>
      </nav>
    </div>
  </div>
</template>
