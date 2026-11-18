# Arquitectura y Flujo de Trabajo: Carga Masiva de Solicitudes

Este documento describe la estrategia de diseño adoptada por el equipo para resolver la creación masiva de Solicitudes (RequestDetails) por parte de los Jefes de Servicio. El objetivo principal de este flujo es garantizar la consistencia de los datos, prevenir condiciones de carrera (Race Conditions) y optimizar el rendimiento de la base de datos evitando el problema de N+1 consultas.

## 1. El Problema a Resolver
Según las reglas de negocio, un Jefe de Servicio puede enviar peticiones que contienen múltiples personas, múltiples fechas y múltiples tipos de comida en una sola transacción. 
Si este proceso se maneja de forma ingenua (con bucles anidados que consulten la base de datos iteración tras iteración), nos exponemos a tres grandes riesgos:
1. **Problema N+1:** Colapso de rendimiento por miles de consultas individuales a PostgreSQL.
2. **Race Conditions en Cupos:** Si dos peticiones simultáneas consultan el mismo cupo, podrían clasificar solicitudes como "Regulares" rompiendo el límite real establecido.
3. **Manejo de Duplicados:** Inconsistencia si una operación en lote falla a la mitad por un registro duplicado.

---

## 2. Estrategia de Solución Implementada

### A. Capa Web: DTOs y Validación Temprana
Se utiliza **Pydantic** como validador de entrada (Input DTO). Antes de que el flujo llegue a los servicios del sistema, el controlador exige un objeto JSON (`read_json_object`) y Pydantic garantiza que la estructura, los tipos y los campos obligatorios cumplen el contrato. El cuerpo ausente, ilegible o `null` responde `400` (`invalid_json`); un JSON válido que no es un objeto `{...}` (array, string, etc.) responde `400` (`bad_request`); un objeto que no cumple el DTO responde `HTTP 422` (`validation_error`).

### B. Estrategia de Duplicados: "Todo o Nada" (Transaccional)
Se optó por una política transaccional estricta. Al recibir el lote de datos, el servicio extrae todos los IDs y hace **1 sola consulta masiva** a la base de datos para verificar si alguna de las combinaciones (Persona + Fecha + Comida) ya existe. 
* Si se encuentra al menos un duplicado, se aborta la transacción completa y se devuelve un `HTTP 409 Conflict` detallando qué registro causó la falla.
* **Justificación:** Garantiza cumplimiento ACID y evita estados intermedios inconsistentes.

### C. Exclusión Mutua (Pessimistic Locking)
Para asignar correctamente la condición de "Regular" o "Excepción", el sistema necesita consultar cuántas viandas ya consumieron el cupo. Para evitar que otra transacción modifique ese número en milisegundos, aplicamos un **Bloqueo Pesimista** utilizando `SELECT ... FOR UPDATE` sobre la fila correspondiente de la tabla `Quota`. Esto obliga a transacciones concurrentes a encolarse ordenadamente.

### D. Persistencia: Inserción Masiva (Bulk Insert)
Los objetos `RequestDetail` se instancian en la memoria de Python y se guardan mediante `add_all()` (Bulk Insert). Esto reduce la escritura a una (1) única transacción SQL final.

---

## 3. Diagrama de Secuencia del Flujo

```mermaid
sequenceDiagram
    actor Jefe as Jefe de Servicio (Vue.js)
    participant API as Controlador API (Flask)
    participant DTO as Pydantic Validator
    participant Service as RequestDetailService
    participant DB as PostgreSQL

    Jefe->>API: POST /api/requests (JSON Lote)
    API->>DTO: Valida formato y campos
    
    alt Formato Inválido
        DTO-->>Jefe: 422 Unprocessable Entity (Detalle errores)
    else Formato Válido
        API->>Service: Datos sanitizados
        Service->>DB: SELECT masivo de duplicados
        
        alt Existen Duplicados
            DB-->>Service: Registros existentes
            Service-->>Jefe: 409 Conflict (Ej: Juan Perez ya tiene vianda)
        else Todo OK
            Service->>DB: SELECT FOR UPDATE en tabla Quotas
            Note right of DB: Bloqueo Pesimista activado
            DB-->>Service: Cupo disponible
            Service->>Service: Lógica de negocio (Calcula Regulares/Excepciones)
            Service->>DB: BULK INSERT (RequestDetails)
            DB->>DB: COMMIT y Liberación del Lock
            Service-->>Jefe: 201 Created
        end
    end
```
