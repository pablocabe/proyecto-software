<script setup>
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';
import { useSessionStore } from '../stores/session';

const router = useRouter();
const session = useSessionStore();
const isMenuOpen = ref(false);
const isDarkMode = ref(false);

const toggleDarkMode = () => {
  isDarkMode.value = !isDarkMode.value;
  const theme = isDarkMode.value ? 'dark' : 'light';
  document.documentElement.setAttribute('data-bs-theme', theme);
  localStorage.setItem('theme', theme);
};

onMounted(() => {
  const savedTheme = localStorage.getItem('theme') || 'light';
  isDarkMode.value = savedTheme === 'dark';
  document.documentElement.setAttribute('data-bs-theme', savedTheme);
});

const handleLogout = () => {
  session.logout();
  router.push({ name: 'login' });
};

const toggleMenu = () => {
  isMenuOpen.value = !isMenuOpen.value;
};
</script>

<template>
  <div class="min-vh-100 d-flex flex-column bg-body text-body position-relative">
    <main class="flex-grow-1 d-flex flex-column p-4">
      <RouterView />
    </main>

    <div class="position-absolute bottom-0 end-0 p-3">
      <div class="d-flex gap-2 align-items-end">
        <button
          class="btn btn-secondary rounded-circle shadow d-flex align-items-center justify-content-center"
          type="button"
          @click="toggleDarkMode"
          title="Alternar tema oscuro/claro"
          style="width: 56px; height: 56px"
        >
          <span class="fs-4">{{ isDarkMode ? '☀️' : '🌙' }}</span>
        </button>

        <div class="dropdown dropup">
          <button
            class="btn btn-secondary rounded-circle shadow d-flex align-items-center justify-content-center"
            type="button"
            @click="toggleMenu"
            aria-label="Menú kiosco"
            style="width: 56px; height: 56px"
          >
            <span class="fs-4">⚙</span>
          </button>
          <ul
            class="dropdown-menu shadow mb-2"
            :class="{ 'd-block': isMenuOpen }"
            style="bottom: 100%; right: 0; left: auto; position: absolute"
          >
            <li><h6 class="dropdown-header">Sector Comedor</h6></li>

            <li><button class="dropdown-item" type="button" @click.prevent>Entregas del turno</button></li>
            <li><button class="dropdown-item" type="button" @click.prevent>Totales del día</button></li>
            <li><button class="dropdown-item" type="button" @click.prevent>Registrar vianda</button></li>

            <li><hr class="dropdown-divider"></li>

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
