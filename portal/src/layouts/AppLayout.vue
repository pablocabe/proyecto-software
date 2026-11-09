<script setup>
import AppTopbar from '../components/layout/AppTopbar.vue';
import AppSidebar from '../components/layout/AppSidebar.vue';
</script>

<template>
  <div class="d-flex flex-column min-vh-100 app-shell">
    <AppTopbar />
    <div class="d-flex flex-grow-1">
      <AppSidebar />
      <main class="flex-grow-1 p-3 p-md-4 w-100 app-workspace">
        <RouterView />
      </main>
    </div>
  </div>
</template>
