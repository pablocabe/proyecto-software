<!--
  Componente raíz del portal. Permanece montado al navegar. RouterView
  intercambia la vista según la URL.
-->

<script setup>
import { RouterView } from 'vue-router';
</script>

<template>
  <RouterView />
</template>
