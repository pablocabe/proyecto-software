# Documentación del Proyecto — Hospital "Sor María Ludovica"
## Sistema de Gestión del Servicio de Alimentación y Dietética (Etapa 1)

Bienvenido al centro de documentación técnica y funcional del proyecto. Este repositorio contiene las especificaciones, decisiones de arquitectura, estándares de desarrollo y herramientas de prueba de la **Etapa 1** (aplicación privada en Flask + Jinja, modelo relacional y API REST) y el contrato de las ampliaciones de la **Etapa 2**.

---

##  Mapa de Documentación

A continuación se presenta el catálogo completo de documentos disponibles en esta carpeta:

| Documento | Enfoque Principal | Audiencia Objetivo | Temas Clave |
|---|---|---|---|
| **[`ENUNCIADO.md`](./ENUNCIADO.md)** | Especificación Oficial | Todos / Docentes | Requisitos funcionales, roles, permisos (`modulo_accion`), endpoints exigidos (§9) y criterios de evaluación. |
| **[`AMPLIACIONES_API_ETAPA2.md`](./AMPLIACIONES_API_ETAPA2.md)** | Contrato de la API — Etapa 2 | Desarrolladores / Portal | Endpoints nuevos y cambios sobre la Etapa 1: entrada, salida, reglas y errores reales (`google`, `configuration`, `health`, pedidos, autorizaciones, cupos, entregas, resúmenes y CSV). |
| **[`RULES.md`](./RULES.md)** | Estándares del Equipo | Desarrolladores | Stack (Python 3.14.4, Poetry 2.4.1), Git/GitLab, Conventional Commits, capas MVC, imports en cabecera y cruce entre dominios. |
| **[`DOMAIN.md`](./DOMAIN.md)** | Vocabulario de Negocio | Todos | Lenguaje ubicuo: sectores, personal, turnos de comida, cupos, solicitudes, autorizaciones, entregas y trazabilidad. |
| **[`EXCEPCIONES_Y_MANEJO_DE_ERRORES.md`](./EXCEPCIONES_Y_MANEJO_DE_ERRORES.md)** | Arquitectura de Errores | Desarrolladores | Jerarquía de excepciones (`src/core/exceptions/`), SRP, manejadores centralizados (`src/web/handlers/error.py`), discriminación JSON/HTML y mapeo HTTP. |
| **[`LOGS.md`](./LOGS.md)** | Registro de eventos y errores | Desarrolladores | Logger en `create_app`, login/logout, `after_request` para 4xx/5xx y traza de excepciones no controladas. |
| **[`ARQUITECTURA_SOLICITUDES.md`](./ARQUITECTURA_SOLICITUDES.md)** | Concurrencia y Lotes | Desarrolladores | Carga masiva de pedidos, transaccionalidad ACID todo-o-nada, bloqueo pesimista (`SELECT FOR UPDATE`) y mitigación de consultas N+1. |
| **[`LAYOUT.md`](./LAYOUT.md)** | Diseño UI Privada | Desarrolladores Web | Cáscara Jinja (`layout.html`), herencia de bloques (`title`, `content`), navbar responsive, mensajes flash Bootstrap y modo oscuro. |
| **[`UTILS.md`](./UTILS.md)** | Utilidades Transversales | Desarrolladores | Hash y verificación de credenciales con salt (Argon2id/bcrypt) y adaptador puro de fechas ISO (`YYYY-MM-DD`). |
| **[`ZONA_HORARIA.md`](./ZONA_HORARIA.md)** | Manejo Temporal | Desarrolladores | Almacenamiento riguroso en UTC (`timestamptz` / JWT) y conversión a hora de Argentina (`America/Argentina/Buenos_Aires`) únicamente en vistas. |
| **[`JWT.md`](./JWT.md)** | Access token de la API | Desarrolladores | Vencimiento de 8 horas y revocación con `users.token_version`. |
| **[`hospital-viandas-seed.postman_collection.json`](./hospital-viandas-seed.postman_collection.json)** | Pruebas de API | Desarrolladores | Colección Postman v2.1.0 con 54 peticiones agrupadas en 9 carpetas, con captura automática de Bearer JWT y variables de entorno. |
| **[`personal_ejemplo.csv`](./personal_ejemplo.csv)** | Fixtures de Prueba | Desarrolladores | Archivo modelo delimitado por comas para pruebas de carga masiva de personal por sector. |

---

## 📂 Organización por Categorías

### 1. Especificación y Negocio
- **[ENUNCIADO.md](./ENUNCIADO.md)**: El pliego de requisitos de la cátedra de Proyecto de Software 2026. Detalla los 4 roles del sistema (*Administrador*, *Jefe de Servicio*, *Servicio de Alimentación*, *Sector Comedor*), las pantallas de la app privada y los contratos de la API REST.
- **[AMPLIACIONES_API_ETAPA2.md](./AMPLIACIONES_API_ETAPA2.md)**: Contrato de lo implementado en la Etapa 2. Ficha por endpoint (tipo, permiso, entrada, salida, reglas y errores) para login con Google, configuración pública, health, pedidos, autorizaciones, cupos, entregas, resúmenes y CSV.
- **[DOMAIN.md](./DOMAIN.md)**: Glosario unificado. Si dos desarrolladores dudan de qué significa "vianda regular", "excepción", "bloqueo" o "cupo semanal", la definición oficial vive en este archivo.

### 2. Estándares, Git y Convenciones
- **[RULES.md](./RULES.md)**: La guía de estilo y operativa diaria:
  - Uso de ramas (`development`, `main`, `feat/*`, `fix/*`).
  - Convención de commits (*Conventional Commits* en español o inglés técnico).
  - Reglas de importación: **estrictamente arriba de todo** (PEP 8), sin imports dentro de funciones.
  - Intercomunicación entre módulos: **siempre a través de Servicios**, nunca accediendo al repositorio de otro módulo.

### 3. Arquitectura del Backend y Persistencia
- **[EXCEPCIONES_Y_MANEJO_DE_ERRORES.md](./EXCEPCIONES_Y_MANEJO_DE_ERRORES.md)**: Arquitectura de excepciones y manejo de errores en dos capas:
  - Los servicios lanzan excepciones de dominio (`ValidationError`, `NotFoundError`, `ConflictError`, `ForbiddenError`).
  - Los controladores gestionan el feedback contextual (flashes y modales 422 en la web; respuestas HTTP específicas en API).
  - `src/web/handlers/error.py` actúa como red de seguridad global para errores no controlados (sobre JSON en `/api/*` y `error.html` en web).
- **[LOGS.md](./LOGS.md)**: Registro básico de eventos y errores. El logger se configura en `create_app`. Login y logout se anotan en los controladores de auth. Los rechazos HTTP no necesitan un logger en cada `except`: un `after_request` registra método, ruta, status y usuario cuando la respuesta es 4xx o 5xx.
- **[ARQUITECTURA_SOLICITUDES.md](./ARQUITECTURA_SOLICITUDES.md)**: Resuelve el desafío crítico de consistencia en el lote de solicitudes:
  - Validación temprana con Pydantic DTOs.
  - Bloqueo pesimista con PostgreSQL (`SELECT ... FOR UPDATE`) sobre la fila de cupo para evitar *race conditions*.
  - Inserción en bloque (`Bulk Insert`) para optimizar el rendimiento.
- **[UTILS.md](./UTILS.md)**: Detalla la centralización de algoritmos de hashing seguro y manipulación de fechas en `src/core/utils/`.
- **[ZONA_HORARIA.md](./ZONA_HORARIA.md)**: Garantiza que nunca se mezclen husos horarios: la base y los tokens operan en UTC; la vista Jinja transforma a hora de Buenos Aires mediante el filtro `hora_ar`.
- **[JWT.md](./JWT.md)**: Qué afirma el access token de la API, cómo se valida en cada request, dónde lo guarda el portal (`sessionStorage`) y cómo logout, cambio de clave/rol y desactivación lo revocan (el logout cierra todas las sesiones del usuario).

### 4. Presentación y Pruebas
- **[LAYOUT.md](./LAYOUT.md)**: Patrón de diseño para las pantallas HTML de Jinja2, estructura del contenedor, navbar y toasts/flashes de Bootstrap 5.
- **[hospital-viandas-seed.postman_collection.json](./hospital-viandas-seed.postman_collection.json)**: Suite integral de pruebas para los 54 endpoints de la API, cubriendo todos los casos de uso del Enunciado §9 (login, perfiles, sectores, personal, cupos, solicitudes, autorizaciones, entregas físicas y estadísticas).

---

##  Rutas de Lectura Sugeridas

```mermaid
flowchart TD
    subgraph Desarrollador["👨‍💻 Nuevo Desarrollador"]
        D1["1. RULES.md<br/>(Entorno y Reglas)"] --> D2["2. DOMAIN.md<br/>(Glosario del Negocio)"]
        D2 --> D3["3. EXCEPCIONES_Y_MANEJO_DE_ERRORES.md<br/>(Manejo de Errores & SRP)"]
        D3 --> D4["4. ARQUITECTURA_SOLICITUDES.md<br/>(Concurrencia & Locking)"]
        D4 --> D5["5. LAYOUT.md & ZONA_HORARIA.md<br/>(Vistas Jinja)"]
    end

    subgraph Docente["🎓 Docente / Evaluador"]
        E1["1. ENUNCIADO.md<br/>(Requisitos Cátedra)"] --> E2["2. RULES.md<br/>(Arquitectura MVC)"]
        E2 --> E3["3. EXCEPCIONES_Y_MANEJO_DE_ERRORES.md<br/>(Contratos HTTP & Errores)"]
        E3 --> E4["4. hospital-viandas-seed.postman_collection.json<br/>(Pruebas de la API REST)"]
    end
```

---

## Reglas de Oro de la Arquitectura (Cheat Sheet)

1. **Flujo Unidireccional:**
   `Controlador` ➡️ `DTO (Pydantic)` ➡️ `Servicio (Negocio)` ➡️ `Repositorio (SQLAlchemy)`
2. **Cruce entre Dominios:**
   Un servicio solo habla con **su** repositorio. Si necesita información o validaciones de otro dominio, invoca al **Servicio** de ese dominio.
3. **Manejo de Excepciones en Dos Capas:**
   Los servicios lanzan excepciones tipadas de `src/core/exceptions/`. Los controladores gestionan el feedback contextual al usuario (mensajes flash, modales o respuestas API) y `src/web/handlers/error.py` actúa como red de contención global para errores no atrapados y códigos HTTP estándar.
4. **Imports en Cabecera:**
   Todos los imports van al principio del archivo (estándar ➡️ terceros ➡️ locales). Prohibido importar dentro de métodos o funciones.
5. **Tiempo en UTC:**
   La base de datos y los JWTs guardan marcas de tiempo en UTC (`timestamptz`). La hora de Argentina (UTC-3) solo se calcula al renderizar en pantalla.

