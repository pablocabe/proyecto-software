# Dominio — Gestión del servicio de alimentación

Lenguaje común del equipo para el sistema del Hospital “Sor María Ludovica” (Servicio de Alimentación y Dietética).

> Acá definimos **qué significan las cosas del negocio**.  
> Cómo escribimos código, commits y carpetas está en `[RULES.md](./RULES.md)`.

Si dos personas usan la misma palabra para dos conceptos distintos, se corrige **acá** primero.

---

## 1. Contexto en una frase

Digitalizar el circuito de **solicitud → autorización → entrega** de comidas del personal autorizado por sector, manteniendo trazabilidad de cantidades pedidas, autorizadas y entregadas.

---



## 2. Etapas del producto


| Etapa               | Qué incluye                                                                   | Entrega    |
| ------------------- | ----------------------------------------------------------------------------- | ---------- |
| **Etapa 1** (ahora) | App privada de **Administrador** (Flask + Jinja), modelo de datos, **API**    | 16/10/2026 |
| **Etapa 2**         | Front Vue.js para Jefe de Servicio, Servicio de Alimentación y Sector Comedor | Posterior  |


---



## 3. Actores y roles

Cada **usuario** del sistema tiene **un único rol**.


| Rol                          | Quién es                 | Qué hace (visión global)                                                                                                                        |
| ---------------------------- | ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------- |
| **Administrador**            | Gestión del sistema      | Usuarios, roles, sectores, personal, tipos de menú, parámetros. Acceso a la app privada.                                                        |
| **Jefe de Servicio**         | Responsable de un sector | Declara pedidos nominados de su sector; consulta cupos; puede gestionar **Personal fijo** de su sector (no Residentes); no autoriza ni entrega. |
| **Servicio de Alimentación** | Área de alimentación     | Revisa, autoriza/rechaza pedidos; administra cupos; gestiona personal (incl. Residentes); consulta totales.                                     |
| **Sector Comedor**           | Entrega física           | Consulta autorizaciones; registra entregas y quién retiró.                                                                                      |


Reglas clave de asociación a sector:

- La asociación no se carga en el módulo de usuarios. Se hace al crear o modificar un sector, y el listado muestra solo usuarios con rol Jefe de Servicio.
- Un jefe tiene como máximo un sector. Hasta que se lo asigna, no tiene ninguno.
- Un sector puede tener **varios** jefes; todos gestionan los pedidos de ese sector.
- Admin / Servicio de Alimentación / Comedor: **sin** sector asociado.
- Si un jefe cambia de rol → se elimina la asociación al sector.
- No asociar usuarios a un sector **inactivo**.
- No desactivar un sector con usuarios **activos**.

---



## 4. Usuario vs Personal (no confundir)


| Concepto     | Significa                                         | ¿Tiene login?   |
| ------------ | ------------------------------------------------- | --------------- |
| **Usuario**  | Quien **usa** la aplicación                       | Sí              |
| **Personal** | Persona para la que se **piden/entregan** comidas | No (en general) |


Excepción frecuente: un Jefe de Servicio puede ser usuario **y** figurar como personal autorizado para comidas.

---



## 5. Vocabulario del circuito de comidas


| Término                    | Definición                                                                                                                                                                                                                                                                            |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Sector / servicio**      | Área del hospital (Quirofano, Laboratorio, etc.). Unidad organizativa de pedidos y cupos.                                                                                                                                                                                             |
| **Tipo de comida**         | `desayuno` | `almuerzo` | `merienda` | `cena`. Se gestionan **por separado**.                                                                                                                                                                                                         |
| **Tipo de menú**           | `general` | `vegetariano` | `celiaco`. Dato de catálogo en tabla propia.                                                                                                                                                                                                              |
| **Tipo de personal**       | Catálogo (ej. `personal_fijo`, `residente`). Tabla propia + FK.                                                                                                                                                                                                                       |
| **Pedido / solicitud**     | Pedido **nominado**: siempre asociado a una persona identificada (DNI, etc.). **No existen viandas anónimas.**                                                                                                                                                                        |
| **Regular**                | Persona incorporada al pedido **dentro** del cupo del sector + tipo de comida + fecha.                                                                                                                                                                                                |
| **Excepción**              | Persona incorporada **después** de agotar el cupo (invitados / extras del jefe). Misma traza; distinta condición.                                                                                                                                                                     |
| **Cupo**                   | Tope de personas **regulares** por sector y tipo de comida. Lo carga el **Servicio de Alimentación** una vez al inicio (configuración, no operación diaria); puede modificarse después. **No** depende del tipo de menú. Las excepciones **no** consumen ni alteran el cupo asignado. |
| **Autorización**           | Decisión del Servicio de Alimentación sobre lo solicitado; **no pisa** el pedido original. Aplica a **todas** las solicitudes (regulares y excepciones).                                                                                                                              |
| **Entrega**                | Registro en comedor de que una comida autorizada fue retirada; no se entrega dos veces. Una persona puede retirar varias viandas (propias + de terceros).                                                                                                                             |
| **Responsable del retiro** | Quien efectivamente se lleva la/s vianda/s; queda registrado aunque no sea el destinatario de cada comida.                                                                                                                                                                            |
| **Trazabilidad**           | Conservar quién pidió, autorizó y retiró; fechas/horas/usuarios en operaciones relevantes.                                                                                                                                                                                            |




### Nominado, cupos y excepciones (clase)

- Toda vianda va asociada a una persona concreta (nombre, apellido, DNI). Los invitados del jefe del sector se contemplan como **excepciones**, no como pedidos anónimos.
- El **cupo** aplica solo a personas **regulares**. Lo define y carga el **Servicio de Alimentación** al comienzo (una vez por sector + tipo de comida); no se redefine día a día, aunque **sí** puede modificarse cuando haga falta.
- Las **excepciones no afectan** el cupo asignado: no lo consumen ni lo cambian. Quien supera el tope regular se marca como excepción; el número de cupo permanece.
- Al revisar un pedido, el Servicio de Alimentación debe ver **con claridad** cuántas comidas son regulares y cuántas son excepciones (totales diferenciados).
- El **Administrador** configura el sistema; cupos y autorizaciones los opera el **Servicio de Alimentación**.
- Regular y Excepción deben distinguirse en todo el circuito (carga, autorización, entrega).
- **Pendiente de acuerdo con el profesor (UI Etapa 2):** un solo flujo de carga para el jefe vs. listado de regulares + formulario aparte para excepciones. El modelo debe soportar ambas presentaciones.



### Autorización por comida

Cada tipo de comida se autoriza **de forma independiente**. No se aprueban “las 4 comidas del día” como un bloque único. Más adelante en la interfaz debe existir la posibilidad de agilizar las autorizaciones y aprobar todo junto, pero serían autorizaciones individuales agrupadas en todo caso.

### Personal fijo vs residente

- **Personal fijo:** un sector a la vez; solo entra en pedidos de **ese** sector.
- **Residente:** empleado temporal que rota entre servicios; puede no tener sector fijo; puede incorporarse a pedidos de **cualquier** sector y también debe comer.
- Alta/edición de **Residentes:** a cargo del **Servicio de Alimentación**. El Jefe de Servicio solo puede buscarlos y sumarlos a pedidos; al crear Personal fijo, el sector se toma del jefe autenticado (no del cliente).



### Entrega en el comedor

- Canales operativos (contexto): mostrador en el hospital e identificación al retirar (típicamente por DNI).
- Búsqueda flexible: DNI, nombre o apellido (¿quien retira por un compañero a menudo no recuerda el DNI? Consultarle al profesor).
- Relación **no es 1:1**: una persona puede retirar varias viandas autorizadas en la misma operación.
- Cada comida autorizada se marca como entregada al retirarse; si alguien ya retiró la de un compañero, ese compañero **no** puede volver a retirarla.
- Queda registrado **quién** fue el responsable efectivo del retiro.



### Menú en el pedido

Al sumar una persona al pedido, se copia el tipo de menú de su ficha. Cambios posteriores en la ficha **no** alteran pedidos históricos.

### Soft-delete

Si hay historial (pedidos, autorizaciones, entregas), **desactivar** en lugar de borrar (usuarios, sectores, personal).

---



## 6. Módulos de la Etapa 1 (app privada)

Alcance principal del **Administrador** (Flask + Jinja), más la API para la etapa siguiente:

1. **Layout** base Jinja (nav, sesión, flashes).
2. **Usuarios** (CRUD, rol, sector si aplica, búsqueda/filtros, paginación) — solo Admin.
3. **Roles, permisos y bloqueo** (permisos `modulo_accion`; admin no bloqueable) — solo Admin.
4. **Login y sesiones** (Flask-Session; auth manual).
5. **Sectores** — solo Admin.
6. **Personal** (+ importación CSV) — Admin, **Jefe de Servicio** y **Servicio de Alimentación** pueden gestionarlo (con scoping por rol; ver invariantes / API).
7. **Cupos** (configuración del Servicio de Alimentación vía API: se definen una vez, se pueden modificar; no son carga diaria; el Jefe solo consulta los de su sector).
8. **Ajustes del sistema** (tamaño de página, mantenimiento, mensaje) — solo Admin.

Detalle funcional: [ENUNCIADO.md](./ENUNCIADO.md) (transcripción del PDF de cátedra).

---



## 7. Identificadores técnicos sugeridos

Para alinear código, BD y API (inglés / snake_case). Los textos de UI siguen en español.


| Dominio (ES)        | Código / API / BD (sugerido)                          |
| ------------------- | ----------------------------------------------------- |
| Usuario             | `user`                                                |
| Rol                 | `role`                                                |
| Permiso             | `permission` (`user_index`, …)                        |
| Sector              | `sector`                                              |
| Personal            | `staff` o `person` (elegir **uno** y no mezclar)      |
| Tipo de personal    | `staff_type`                                          |
| Tipo de menú        | `menu_type`                                           |
| Tipo de comida      | `meal_type` (`breakfast`, `lunch`, `snack`, `dinner`) |
| Cupo                | `quota`                                               |
| Pedido / solicitud  | `order` / `request` (elegir **uno**)                  |
| Regular / Excepción | `regular` / `exception`                               |
| Autorización        | `authorization`                                       |
| Entrega             | `delivery`                                            |


Cuando el grupo elija entre alternativas (`staff` vs `person`, etc.), se deja asentado en esta tabla y no se cambia sin acuerdo.

---



## 8. Invariantes que el modelo debe respetar

1. Cantidades **pedidas**, **autorizadas** y **entregadas** quedan diferenciadas.
2. Autorizar no sobrescribe lo solicitado.
3. Condición Regular/Excepción se mantiene en el circuito posterior.
4. No hay viandas anónimas: toda solicitud/entrega está nominada a una persona.
5. Autorización y entrega son **por tipo de comida**, no por “día completo”.
6. Una comida autorizada no se entrega más de una vez (aunque el retiro sea colectivo).
7. Toda entrega registra el **responsable del retiro**.
8. Cupo: tope de **regulares** por sector + tipo de comida; una persona regular = una unidad, independiente del menú; lo carga Servicio de Alimentación (definición inicial, modificable; no es día a día).
9. Las excepciones **no** modifican ni consumen el cupo; al autorizar deben verse totales claros de regulares vs. excepciones.
10. Unicidades típicas: email de usuario; nombre de sector; DNI de personal; un cupo vigente por sector + tipo de comida.

---



## 9. Cómo mantener este archivo

- Nueva regla de negocio de clase o del enunciado → una fila o bullet acá.
- Ambigüedad en una reunión → se define el término y se actualiza la tabla.
- No copiar acá estilo de código ni formato de commits (eso es `RULES.md`).

