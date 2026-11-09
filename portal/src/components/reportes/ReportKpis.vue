<script setup>
defineProps({
  requests: { type: Object, default: null },
  authorizations: { type: Object, default: null },
  deliveries: { type: Object, default: null },
  loading: { type: Boolean, default: false },
});

function formatNumber(value) {
  if (value === null || value === undefined) return '—';
  return new Intl.NumberFormat('es-AR').format(value);
}
</script>

<template>
  <div class="row g-3 mb-4" aria-label="Indicadores de reportes">
    <div class="col-sm-6 col-xl-4">
      <div class="card border-0 shadow-sm h-100">
        <div class="card-body">
          <h2 class="h6 text-secondary">Pedidos</h2>
          <p class="fs-2 fw-bold mb-2">
            {{ loading ? '...' : formatNumber(requests?.total_requested) }}
          </p>
          <div class="small text-secondary">
            <div>Regulares: {{ formatNumber(requests?.regular) }}</div>
            <div>Excepciones: {{ formatNumber(requests?.exception) }}</div>
            <div>Almuerzos de residentes: {{ formatNumber(requests?.resident_lunches) }}</div>
          </div>
        </div>
      </div>
    </div>

    <div class="col-sm-6 col-xl-4">
      <div class="card border-0 shadow-sm h-100">
        <div class="card-body">
          <h2 class="h6 text-secondary">Autorizaciones</h2>
          <p class="fs-2 fw-bold mb-2">
            {{ loading ? '...' : formatNumber(authorizations?.total_authorized) }}
          </p>
          <div class="small text-secondary">
            <div>Solicitados: {{ formatNumber(authorizations?.total_requested) }}</div>
            <div>Sin autorizar: {{ formatNumber(authorizations?.difference) }}</div>
          </div>
        </div>
      </div>
    </div>

    <div class="col-sm-6 col-xl-4">
      <div class="card border-0 shadow-sm h-100">
        <div class="card-body">
          <h2 class="h6 text-secondary">Entregas</h2>
          <p class="fs-2 fw-bold mb-2">
            {{ loading ? '...' : formatNumber(deliveries?.total_delivered) }}
          </p>
          <div class="small text-secondary">
            <div>Autorizados: {{ formatNumber(deliveries?.total_authorized) }}</div>
            <div>Sin entregar: {{ formatNumber(deliveries?.difference) }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
