<script setup>
defineProps({
  person: { type: Object, required: true },
});
defineEmits(['select']);
</script>

<template>
  <button class="list-group-item list-group-item-action p-3 fs-5" @click="$emit('select', person)">
    <div class="fw-bold">{{ person.personnel.first_name }} {{ person.personnel.last_name }}</div>
    <div class="text-muted fs-6">
      DNI: {{ person.personnel.dni }} • Sector: {{ person.personnel.sector_name || 'Sin sector' }}
    </div>
  </button>
</template>
