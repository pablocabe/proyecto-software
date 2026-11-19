<script setup>
import { onMounted, onUnmounted, ref } from 'vue';
import { useRouter } from 'vue-router';
import { useSessionStore } from '../stores/session';
import { useTheme } from '../composables/useTheme.js';
import TurnDeliveriesPanel from '../components/kiosco/panels/TurnDeliveriesPanel.vue';
import DayTotalsPanel from '../components/kiosco/panels/DayTotalsPanel.vue';
import AppIcon from '../components/ui/AppIcon.vue';

const router = useRouter();
const session = useSessionStore();
const isMenuOpen = ref(false);
const menuContainerRef = ref(null);
const { isDarkMode, toggleTheme } = useTheme();
const activePanel = ref(null);

const handleLogout = async () => {
  await session.logout();
  router.push({ name: 'login' });
};

const toggleMenu = () => {
  isMenuOpen.value = !isMenuOpen.value;
};

function openPanel(panel) {
  activePanel.value = panel;
  isMenuOpen.value = false;
}

function handlePointerDown(e) {
  if (isMenuOpen.value && menuContainerRef.value && !menuContainerRef.value.contains(e.target)) {
    isMenuOpen.value = false;
  }
}

function handleKeyDown(e) {
  if (e.key === 'Escape' && isMenuOpen.value) {
    isMenuOpen.value = false;
  }
}

onMounted(() => {
  document.addEventListener('pointerdown', handlePointerDown);
  document.addEventListener('keydown', handleKeyDown);
});

onUnmounted(() => {
  document.removeEventListener('pointerdown', handlePointerDown);
  document.removeEventListener('keydown', handleKeyDown);
});
</script>

<template>
  <div class="min-vh-100 d-flex flex-column app-shell position-relative">
    <main class="flex-grow-1 d-flex flex-column p-4">
      <slot />
    </main>

    <TurnDeliveriesPanel v-if="activePanel === 'turn'" @close="activePanel = null" />
    <DayTotalsPanel v-if="activePanel === 'totals'" @close="activePanel = null" />

    <div ref="menuContainerRef" class="position-absolute bottom-0 end-0 p-3">
      <div class="d-flex gap-2 align-items-end">
        <button
          class="btn btn-outline-secondary rounded-circle d-flex align-items-center justify-content-center"
          type="button"
          @click="toggleTheme"
          title="Alternar tema oscuro/claro"
          aria-label="Cambiar tema claro u oscuro"
          style="width: 56px; height: 56px; font-size: 0.7rem"
        >
          <span class="fw-semibold">{{ isDarkMode ? 'Claro' : 'Oscuro' }}</span>
        </button>

        <div class="dropdown dropup">
          <button
            class="btn btn-outline-secondary rounded-circle d-flex align-items-center justify-content-center"
            type="button"
            @click="toggleMenu"
            aria-label="Menú kiosco"
            style="width: 56px; height: 56px"
          >
            <AppIcon name="gear" :size="22" />
          </button>
          <ul
            class="dropdown-menu kiosk-menu mb-2"
            :class="{ 'd-block': isMenuOpen }"
            style="bottom: 100%; right: 0; left: auto; position: absolute"
          >
            <li><h6 class="dropdown-header">Sector Comedor</h6></li>

            <li>
              <button class="dropdown-item" type="button" @click="openPanel('turn')">
                Entregas del turno
              </button>
            </li>
            <li>
              <button class="dropdown-item" type="button" @click="openPanel('totals')">
                Totales del día
              </button>
            </li>

            <li><hr class="dropdown-divider" /></li>

            <li>
              <button class="dropdown-item text-danger" type="button" @click="handleLogout">
                Cerrar sesión
              </button>
            </li>
          </ul>
        </div>
      </div>
    </div>
  </div>
</template>
