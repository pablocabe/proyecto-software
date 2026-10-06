# Documentación de Utilidades (Utils)

Este documento detalla los servicios implementados en la carpeta `src/core/utils/` para centralizar la lógica de negocio, evitar la duplicación de código.

## Módulo de Hashing

Este módulo encapsula la lógica de encriptación y verificación de credenciales de los usuarios, garantizando que el flujo de autenticación se maneje de forma segura y manual.

- **¿Cómo funciona el hash?** Se utiliza la función `hashpw` para generar la contraseña encriptada y `checkpw` para validarla durante el login. Antes de aplicar el algoritmo de encriptación, la librería genera automáticamente un *salt* (una cadena criptográfica aleatoria de bytes) que se concatena a la contraseña en texto plano. Esto asegura que si dos usuarios distintos utilizan exactamente la misma contraseña, los hashes resultantes almacenados en la base de datos serán completamente diferentes.
- **¿Por qué elegimos bcrypt sobre Argon2?** El documento técnico exige que las contraseñas se almacenen utilizando un hash seguro, mencionando como ejemplos válidos tanto a bcrypt como a Argon2. Optamos por **bcrypt** porque es un estándar de la industria sumamente probado, estable y con una curva de integración muy amigable en Python. Mientras que Argon2 requiere sintonizar parámetros complejos (como uso de memoria, iteraciones de CPU y paralelismo) para ser implementado correctamente, bcrypt ajusta su factor de costo (*work factor*) de forma mucho más directa, cumpliendo a la perfección con la seguridad requerida para el nivel de esta aplicación.



## Módulo de Fechas

Este servicio actúa como un adaptador para estandarizar el manejo del tiempo entre el motor PostgreSQL, la lógica en Python y las peticiones JSON de la API.

- **¿Cómo funciona?** Provee funciones puras dedicadas a transformar cadenas de texto ISO (`YYYY-MM-DD`) en objetos `datetime.date`, formatear objetos de fecha hacia texto, y calcular rangos de fechas iterables a partir de un inicio y un fin.
- **¿Por qué lo implementamos?** Dado que el backend requiere constantemente "desarmar" los pedidos con periodicidad semanal o mensual en filas diarias atómicas. Encapsular esta lógica previene la duplicación constante de importaciones de `datetime` en los distintos controladores de Flask, asegura una única fuente de verdad para el formato temporal de la API, y hace que el código sea mucho más limpio y fácil de mantener.
- **¿Y la hora en las pantallas Jinja?** Eso no va acá. Ver `[ZONA_HORARIA.md](./ZONA_HORARIA.md)` y el filtro `hora_ar` en `src/web/helpers/jinja_filters.py`.

