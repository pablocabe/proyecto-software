// Validaciones de formulario y traducción de errores de API para fichas de personal
// (compartido entre Personal Fijo del Jefe y Residentes en Servicio de Alimentación).

import { messageForApiError } from './httpErrors.js';

export const NAME_REGEX = /^[A-Za-zÁÉÍÓÚáéíóúÑñüÜ\s'-]+$/;
export const DNI_REGEX = /^\d{7,8}$/;

/**
 * Verifica si un DNI tiene el formato válido de 7 u 8 dígitos numéricos.
 * @param {string|number} value
 * @return {boolean}
 */
export function isValidDni(value) {
  return DNI_REGEX.test(String(value ?? '').trim());
}

/**
 * Determina si un registro de personal corresponde a un médico Residente.
 * @param {Object|null|undefined} person
 * @param {number|null} [residentTypeId=null]
 * @return {boolean}
 */
export function isResidentPerson(person, residentTypeId = null) {
  if (!person) return false;
  if (residentTypeId != null && person.personnel_type?.id === residentTypeId) {
    return true;
  }
  const typeName = (person.personnel_type?.name || '').toLowerCase();
  return typeName === 'residente' || person.is_resident === true;
}

/**
 * Busca el ID de un tipo de personal por su nombre (comparación insensible a mayúsculas/espacios).
 * @param {Array<{id: number, name: string}>} [types=[]]
 * @param {string} [typeName='']
 * @return {number|null}
 */
export function findPersonnelTypeId(types = [], typeName = '') {
  if (!Array.isArray(types) || !typeName) return null;
  const target = String(typeName).trim().toLowerCase();
  const found = types.find((t) => (t?.name || '').trim().toLowerCase() === target);
  return found ? found.id : null;
}

export const DNI_CONFLICT_MESSAGES = {
  dni_taken: 'Ya existe una persona registrada con este DNI.',
  jefe_other_sector: 'No podés agregar a esta persona porque es jefe de otro sector.',
  jefe_same_sector: 'Esta persona ya es jefe de este sector.',
};

function firstCode(value) {
  return Array.isArray(value) ? value[0] : value;
}

/**
 * Crea un objeto vacío de errores de campos de personal.
 */
export function emptyPersonnelErrors() {
  return {
    firstName: '',
    lastName: '',
    dni: '',
    menuTypeId: '',
  };
}

/**
 * Valida los campos comunes de una ficha de personal (nombre, apellido, DNI y menú).
 * @param {Object} data
 * @param {string} data.firstName
 * @param {string} data.lastName
 * @param {string} data.dni
 * @param {number|string} data.menuTypeId
 * @return {{ valid: boolean, errors: { firstName: string, lastName: string, dni: string, menuTypeId: string } }}
 */
export function validatePersonnelFields({
  firstName = '',
  lastName = '',
  dni = '',
  menuTypeId = '',
}) {
  const errors = emptyPersonnelErrors();
  let valid = true;

  const fName = String(firstName).trim();
  if (!fName) {
    errors.firstName = 'El nombre es obligatorio.';
    valid = false;
  } else if (!NAME_REGEX.test(fName)) {
    errors.firstName = 'El nombre solo puede contener letras y espacios.';
    valid = false;
  }

  const lName = String(lastName).trim();
  if (!lName) {
    errors.lastName = 'El apellido es obligatorio.';
    valid = false;
  } else if (!NAME_REGEX.test(lName)) {
    errors.lastName = 'El apellido solo puede contener letras y espacios.';
    valid = false;
  }

  const d = String(dni).trim();
  if (!d) {
    errors.dni = 'El DNI es obligatorio.';
    valid = false;
  } else if (!DNI_REGEX.test(d)) {
    errors.dni = 'El DNI debe contener solo números (7 u 8 dígitos).';
    valid = false;
  }

  if (!menuTypeId) {
    errors.menuTypeId = 'Debés seleccionar un tipo de menú.';
    valid = false;
  }

  return { valid, errors };
}

/**
 * Mapea un error HTTP de /api/personnel (409 / 422 / otros) a errores por campo y error global.
 * @param {unknown} err
 * @param {string} fallbackMessage
 * @return {{ fieldErrors: { firstName: string, lastName: string, dni: string, menuTypeId: string }, globalError: string }}
 */
export function parsePersonnelApiError(err, fallbackMessage = 'No se pudo guardar la ficha.') {
  const fieldErrors = emptyPersonnelErrors();
  let globalError = '';

  const fields = err?.fields;
  const dniMessage =
    DNI_CONFLICT_MESSAGES[err?.code] || DNI_CONFLICT_MESSAGES[firstCode(fields?.dni)];

  if (dniMessage) {
    fieldErrors.dni = dniMessage;
  } else if (fields && typeof fields === 'object') {
    if (fields.dni) fieldErrors.dni = firstCode(fields.dni);
    if (fields.first_name) fieldErrors.firstName = firstCode(fields.first_name);
    if (fields.last_name) fieldErrors.lastName = firstCode(fields.last_name);
    if (fields.menu_type_id) fieldErrors.menuTypeId = firstCode(fields.menu_type_id);
    if (
      !fieldErrors.dni &&
      !fieldErrors.firstName &&
      !fieldErrors.lastName &&
      !fieldErrors.menuTypeId
    ) {
      globalError = messageForApiError(err, fallbackMessage);
    }
  } else {
    globalError = messageForApiError(err, fallbackMessage);
  }

  return { fieldErrors, globalError };
}
