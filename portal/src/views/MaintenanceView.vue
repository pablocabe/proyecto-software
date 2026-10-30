<!-- Pantalla que bloquea el portal: mantenimiento o API inalcanzable. -->

<script setup>
defineProps({
  title: {
    type: String,
    default: 'Sitio en mantenimiento',
  },
  message: {
    type: String,
    required: true,
  },
  pending: {
    type: Boolean,
    default: false,
  },
});

defineEmits(['retry']);
</script>

<template>
  <main class="screen">
    <div class="panel">
      <h1>{{ title }}</h1>
      <p>{{ message }}</p>
      <button type="button" :disabled="pending" @click="$emit('retry')">Reintentar</button>
    </div>
  </main>
</template>

<style scoped>
.screen {
  box-sizing: border-box;
  min-height: 100vh;
  margin: 0;
  padding: 1.5rem;
  display: grid;
  place-items: center;
  background: var(--bg);
  color: var(--fg);
}

.panel {
  max-width: 32rem;
  text-align: center;
}

h1 {
  margin: 0 0 0.75rem;
  font-size: 1.5rem;
  font-weight: 650;
}

p {
  margin: 0;
  line-height: 1.5;
}

button {
  margin-top: 1.5rem;
  min-width: 8rem;
  min-height: 48px;
  padding: 0.5rem 1rem;
  border: 0;
  border-radius: 0.25rem;
  background: var(--accent);
  color: var(--on-accent);
  font: inherit;
  cursor: pointer;
}

button:hover:not(:disabled) {
  background: var(--accent-hover);
}

button:disabled {
  opacity: 0.6;
  cursor: default;
}
</style>
