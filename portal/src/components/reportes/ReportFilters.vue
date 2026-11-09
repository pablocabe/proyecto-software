<script setup>
defineProps({
  startDate: { type: String, default: '' },
  endDate: { type: String, default: '' },
  sectorId: { type: [String, Number], default: '' },
  mealTypeId: { type: [String, Number], default: '' },
  menuTypeId: { type: [String, Number], default: '' },
  condition: { type: String, default: '' },
  sectors: { type: Array, default: () => [] },
  mealTypes: { type: Array, default: () => [] },
  menuTypes: { type: Array, default: () => [] },
  loading: { type: Boolean, default: false },
});

const emit = defineEmits([
  'update:startDate',
  'update:endDate',
  'update:sectorId',
  'update:mealTypeId',
  'update:menuTypeId',
  'update:condition',
  'apply',
  'clear',
]);
</script>
