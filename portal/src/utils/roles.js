// Nombres de rol del portal (mismos strings que la API / seed). Una sola fuente.

export const ROLE_JEFE = 'Jefe de Servicio';
export const ROLE_ALIMENTACION = 'Servicio de Alimentación';
export const ROLE_COMEDOR = 'Sector Comedor';

export const HOME_BY_ROLE = {
  [ROLE_JEFE]: 'jefe-pedidos',
  [ROLE_ALIMENTACION]: 'alimentacion-autorizaciones',
  [ROLE_COMEDOR]: 'comedor-kiosco',
};

/** Nombre de ruta inicial del portal según el rol, o null si no aplica. */
export function homeRouteName(role) {
  return HOME_BY_ROLE[role] ?? null;
}

/** True si `role` está en la lista de roles permitidos de la ruta. */
export function roleAllowed(roles, role) {
  return Array.isArray(roles) && roles.includes(role);
}
