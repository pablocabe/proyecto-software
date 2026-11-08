<script setup>
import { computed } from 'vue';
import { useRoute } from 'vue-router';
import { useSessionStore } from '../../stores/session';

const route = useRoute();
const session = useSessionStore();

//Lista de opciones
const menuItems = [
  { name: 'jefe-pedidos', label: 'Pedidos', roles: ['Jefe de Servicio'] },
  { name: 'jefe-historial', label: 'Historial', roles: ['Jefe de Servicio'] },
  {
    name: 'alimentacion-autorizaciones',
    label: 'Autorizaciones',
    roles: ['Servicio de Alimentación'],
  },
  { name: 'alimentacion-cupos', label: 'Cupos', roles: ['Servicio de Alimentación'] },
  { name: 'alimentacion-reportes', label: 'Reportes', roles: ['Servicio de Alimentación'] },
];

//Filtra las opciones según el rol
const visibleItems = computed(() => {
  return menuItems.filter((item) => item.roles.includes(session.user?.role));
});

const isItemActive = (itemName) => {
  if (itemName === 'jefe-pedidos' && route.name === 'jefe-historial') {
    return true;
  }
  return route.name === itemName;
};
</script>

<template>
  <div
    class="offcanvas-md offcanvas-start border-end bg-body-tertiary"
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
              class="nav-link text-body"
              :class="{ 'active text-white': isItemActive(item.name) }"
              :aria-current="isItemActive(item.name) ? 'page' : undefined"
            >
              {{ item.label }}
            </RouterLink>
          </li>
        </ul>
      </nav>
    </div>
  </div>
</template>
