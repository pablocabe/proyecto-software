import { computed, onMounted, ref } from 'vue';

/** Clave actual; se sigue leyendo `theme` por compatibilidad con sesiones previas. */
const STORAGE_KEY = 'portal-theme';
const LEGACY_KEY = 'theme';

const theme = ref(readStoredTheme());

function readStoredTheme() {
  try {
    const stored = localStorage.getItem(STORAGE_KEY) || localStorage.getItem(LEGACY_KEY);
    return stored === 'dark' ? 'dark' : 'light';
  } catch {
    return 'light';
  }
}

function applyTheme(next) {
  const value = next === 'dark' ? 'dark' : 'light';
  theme.value = value;
  const root = document.documentElement;
  root.setAttribute('data-theme', value);
  root.setAttribute('data-bs-theme', value);
  try {
    localStorage.setItem(STORAGE_KEY, value);
    localStorage.setItem(LEGACY_KEY, value);
  } catch {
    // localStorage puede fallar en modo privado; el tema de la sesión igual aplica.
  }
}

/**
 * Tema claro/oscuro alineado al admin: data-theme + data-bs-theme.
 * El script temprano de index.html evita el flash; este composable sincroniza el UI.
 */
export function useTheme() {
  const isDarkMode = computed(() => theme.value === 'dark');

  function toggleTheme() {
    applyTheme(theme.value === 'dark' ? 'light' : 'dark');
  }

  function syncFromDom() {
    const fromDom = document.documentElement.getAttribute('data-theme');
    theme.value = fromDom === 'dark' ? 'dark' : 'light';
  }

  onMounted(() => {
    // Por si el script del <head> no corrió o el valor quedó desfasado.
    applyTheme(readStoredTheme());
  });

  return {
    theme,
    isDarkMode,
    toggleTheme,
    applyTheme,
    syncFromDom,
  };
}
