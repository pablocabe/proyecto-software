<script setup>
import { computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { Offcanvas } from 'bootstrap';

import { roleAllowed } from '../../utils/roles.js';
import { useSessionStore } from '../../stores/session';

const route = useRoute();
const router = useRouter();
const session = useSessionStore();

function closeMobileSidebar() {
  const el = document.getElementById('sidebarMenu');
  if (el) {
    const instance = Offcanvas?.getInstance(el) || window?.bootstrap?.Offcanvas?.getInstance(el);
    if (instance) {
      instance.hide();
    }
  }
}

router.afterEach(() => {
  closeMobileSidebar();
});

const visibleItems = computed(() => {
  return router
    .getRoutes()
    .filter(
      (r) =>
        r.meta?.layout === 'app' &&
        r.meta?.navLabel &&
        roleAllowed(r.meta.roles, session.user?.role),
    )
    .sort((a, b) => (a.meta.navOrder ?? 0) - (b.meta.navOrder ?? 0))
    .map((r) => ({ name: r.name, label: r.meta.navLabel }));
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
              @click="closeMobileSidebar"
            >
              {{ item.label }}
            </RouterLink>
          </li>
        </ul>
      </nav>
    </div>
  </div>
</template>
