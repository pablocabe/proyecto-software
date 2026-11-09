<script setup>
import { ref } from 'vue';

const loading = ref(false);
</script>

<template>
  <section class="reportes">
    <header>
      <h1>Reportes y estadísticas</h1>
      <p>Consultá los pedidos, autorizaciones y entregas de comidas del hospital.</p>
    </header>

    <div class="reportes__resumen">
      <h2>Resumen de comidas</h2>
      <p>Seleccioná un período para consultar las estadísticas.</p>
    </div>

    <p v-if="loading">Cargando reportes...</p>
  </section>
</template>
