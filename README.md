# Gestión de alimentación — Hospital Sor María Ludovica

Sistema web para el Servicio de Alimentación y Dietética del Hospital Interzonal de Agudos Especializado en Pediatría “Sor María Ludovica”. Digitaliza el circuito de comidas del personal: pedido, autorización y entrega, con trazabilidad de lo pedido, lo autorizado y lo retirado.

Trabajo integrador de **Proyecto de Software 2026**, Facultad de Informática, UNLP. 

Integrantes (Grupo 11):

- Blanco Valentín
- Cabe Pablo
- Isla Federico
- Manese Martín
- Tranquillini Nahuel

## Qué resuelve

Hoy el hospital coordina desayuno, almuerzo, merienda y cena con planillas, listados impresos y llamados. El sistema reemplaza ese circuito por una sola aplicación, con tres vistas según el rol:

| Rol | Qué hace |
| --- | --- |
| Jefe de Servicio | Carga pedidos nominados de su sector (diarios, semanales o mensuales), consulta el historial y ve el cupo. |
| Servicio de Alimentación | Revisa pedidos de todos los sectores, autoriza o rechaza, administra cupos y consulta reportes. |
| Sector Comedor | Busca por DNI, nombre o sector, registra la entrega y quién retiró, incluso si retira viandas de otras personas. |

Cada comida se gestiona por separado. Los menús son general, vegetariano y celíaco. Las viandas son siempre de una persona identificada: lo que supera el cupo queda como excepción y no pisa el cupo. La autorización no borra el pedido original, y una comida autorizada no se entrega dos veces.

Hay además un panel de administración (usuarios, roles, sectores, personal y parámetros) y login con usuario o con Google.

## Stack

| Parte | Tecnología |
| --- | --- |
| API y administración | Python 3.14, Flask, SQLAlchemy, Pydantic, PostgreSQL 16 |
| Portal | Vue 3, Vite, Pinia, Vue Router, Bootstrap 5, Chart.js |
| Auth | Sesión Flask en el admin, JWT en la API, Google Identity Services |

## Estructura

```text
admin/        API Flask, panel de administración, modelo y tests
portal/       Aplicación Vue de los tres roles operativos
calculator/   Ejercicio inicial de la cursada
dev.sh        Levanta PostgreSQL, la API y el portal
enunciado.pdf Enunciado de las etapas 1 y 2
```

La documentación del dominio, la API y el portal está en `admin/docs/` y `portal/docs/`.

## Cómo correrlo

Hace falta Docker, Poetry 2.4 y Node 24.12 o superior. El detalle de Python 3.14 y Poetry está en `admin/README.md`.

```bash
cd admin && poetry install && cd ..
cd portal && npm install && cd ..

cp admin/.env.example admin/.env
cp portal/.env.example portal/.env

./dev.sh -r
```

- Portal: http://localhost:5173
- API: http://localhost:5000
- `./dev.sh -h` lista el resto de opciones
- `Ctrl+C` apaga la API y el portal; `./dev.sh --down` apaga PostgreSQL

`./dev.sh -r` recrea las tablas y carga datos de prueba.
