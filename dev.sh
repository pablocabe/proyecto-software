#!/usr/bin/env bash
# ==============================================================================
# Script de Desarrollo Full Stack — Hospital "Sor María Ludovica"
# ==============================================================================
# Opciones disponibles:
#   ./dev.sh              -> Levanta todo (PostgreSQL + Flask + Vue)
#   ./dev.sh -r           -> Levanta todo y resetea/siembra la BD
#   ./dev.sh -d           -> Levanta únicamente la Base de Datos (Docker)
#   ./dev.sh -d -r        -> Levanta y resetea únicamente la Base de Datos
#   ./dev.sh -a           -> Levanta únicamente las aplicaciones (Flask + Vue)
#   ./dev.sh --down       -> Detiene el contenedor de PostgreSQL
#   ./dev.sh -h           -> Muestra esta ayuda
# ==============================================================================

set -e

# Colores de consola
BOLD='\033[1m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Asegurar que herramientas de usuario estén en el PATH
export PATH="$HOME/.local/bin:$PATH"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ADMIN_DIR="$ROOT_DIR/admin"
PORTAL_DIR="$ROOT_DIR/portal"

FLASK_PID=""
VITE_PID=""

show_help() {
    echo -e "${BOLD}${BLUE}Uso:${NC} ./dev.sh [opciones]"
    echo ""
    echo -e "${BOLD}Opciones de ejecución:${NC}"
    echo -e "  ${GREEN}(sin argumentos)${NC}  Levanta todo: Base de datos + Flask API + Vue Portal"
    echo -e "  ${CYAN}-r, --reset${NC}       Resetea y siembra la base de datos (re-crea tablas y seeds)"
    echo -e "  ${CYAN}-d, --db-only${NC}     Levanta únicamente la base de datos (PostgreSQL en Docker)"
    echo -e "  ${CYAN}-a, --apps-only${NC}   Levanta únicamente las aplicaciones web (Flask + Vue)"
    echo -e "  ${CYAN}--down${NC}            Detiene el contenedor Docker de PostgreSQL"
    echo -e "  ${CYAN}-h, --help${NC}        Muestra este menú de ayuda"
    echo ""
    echo -e "${BOLD}Ejemplos comunes:${NC}"
    echo -e "  ./dev.sh -r          # Inicia todo y deja la BD limpia con datos de prueba"
    echo -e "  ./dev.sh -d -r       # Solo resetea la BD sin levantar servidores web"
    echo -e "  ./dev.sh --down      # Apaga el contenedor Docker"
    exit 0
}

# Procesar argumentos
RESET_DB=0
MODE="all" # "all", "db", "apps"
STOP_CONTAINER=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        -r|--reset)
            RESET_DB=1
            shift
            ;;
        -d|--db-only)
            MODE="db"
            shift
            ;;
        -a|--apps-only)
            MODE="apps"
            shift
            ;;
        --down)
            STOP_CONTAINER=1
            shift
            ;;
        -h|--help)
            show_help
            ;;
        *)
            echo -e "${RED}Opción desconocida: $1${NC}"
            echo -e "Ejecutá ${BOLD}./dev.sh -h${NC} para ver la ayuda."
            exit 1
            ;;
    esac
done

# Caso especial: --down
if [ $STOP_CONTAINER -eq 1 ]; then
    echo -e "${YELLOW}Deteniendo contenedor de PostgreSQL (Docker)...${NC}"
    docker compose -f "$ADMIN_DIR/docker-compose.yml" down
    echo -e "${GREEN}✓ Contenedores detenidos correctamente.${NC}"
    exit 0
fi

cleanup() {
    echo -e "\n${YELLOW}Deteniendo servidores web...${NC}"
    if [ -n "$FLASK_PID" ] && kill -0 "$FLASK_PID" 2>/dev/null; then
        echo -e "  - Deteniendo Flask API (PID $FLASK_PID)..."
        kill -TERM "$FLASK_PID" 2>/dev/null || true
    fi
    if [ -n "$VITE_PID" ] && kill -0 "$VITE_PID" 2>/dev/null; then
        echo -e "  - Deteniendo Vue Portal (PID $VITE_PID)..."
        kill -TERM "$VITE_PID" 2>/dev/null || true
    fi
    echo -e "  ${GREEN}✓${NC} La base de datos sigue corriendo en segundo plano."
    echo -e "    (Usá ${BOLD}./dev.sh --down${NC} si querés apagar la base de datos)."
    echo -e "${GREEN}¡Hasta luego!${NC}"
    exit 0
}

trap 'cleanup' SIGINT SIGTERM

echo -e "${BOLD}${BLUE}====================================================${NC}"
echo -e "${BOLD}${BLUE}   Hospital Ludovica — Entorno de Desarrollo Full Stack${NC}"
echo -e "${BOLD}${BLUE}====================================================${NC}\n"

# 1. Iniciar Base de Datos si no es modo apps-only
if [ "$MODE" != "apps" ]; then
    echo -e "${BOLD}1. Iniciando PostgreSQL 16 (Docker)...${NC}"
    if ! command -v docker &>/dev/null; then
        echo -e "${RED}Error: docker no está instalado o no está en el PATH.${NC}"
        exit 1
    fi

    docker compose -f "$ADMIN_DIR/docker-compose.yml" up -d

    echo -e "   Esperando que PostgreSQL esté listo..."
    MAX_TRIES=20
    TRIES=0
    until docker compose -f "$ADMIN_DIR/docker-compose.yml" exec -T db pg_isready -U admin -d ludovica &>/dev/null; do
        TRIES=$((TRIES + 1))
        if [ $TRIES -ge $MAX_TRIES ]; then
            echo -e "${RED}Error: PostgreSQL no respondió a tiempo.${NC}"
            exit 1
        fi
        sleep 1
    done
    echo -e "   ${GREEN}✓ PostgreSQL listo y escuchando en el puerto 5432.${NC}\n"

    # Reset de base de datos si se solicitó -r
    if [ $RESET_DB -eq 1 ]; then
        echo -e "${BOLD}1.1. Reseteando y sembrando base de datos...${NC}"
        (
            cd "$ADMIN_DIR"
            poetry run flask --app web:create_app reset-db
        )
        echo -e "   ${GREEN}✓ Base de datos reiniciada con seeds completos.${NC}\n"
    fi

    # Si era solo db, terminar aquí
    if [ "$MODE" == "db" ]; then
        echo -e "${BOLD}${GREEN}====================================================${NC}"
        echo -e "${BOLD}${GREEN}   ✓ Base de datos PostgreSQL lista.${NC}"
        echo -e "   (Para apagarla: ${BOLD}./dev.sh --down${NC})"
        echo -e "${BOLD}${GREEN}====================================================${NC}\n"
        exit 0
    fi
fi

# 2. Backend Flask
echo -e "${BOLD}2. Iniciando Backend Flask API...${NC}"
if ! command -v poetry &>/dev/null; then
    echo -e "${RED}Error: poetry no está instalado.${NC}"
    exit 1
fi

(
    cd "$ADMIN_DIR"
    poetry run flask --app web:create_app run --debug --port 5000
) &
FLASK_PID=$!
echo -e "   ${GREEN}✓ Flask API corriendo en ${BOLD}http://localhost:5000${NC} (PID: $FLASK_PID)\n"

# 3. Frontend Vue 3 Portal
echo -e "${BOLD}3. Iniciando Frontend Vue 3 Portal...${NC}"
# Cargar NVM si está disponible
if [ -f "$HOME/.nvm/nvm.sh" ]; then
    export NVM_DIR="$HOME/.nvm"
    # shellcheck disable=SC1091
    source "$NVM_DIR/nvm.sh"
    nvm use 24.12.0 &>/dev/null || nvm use default &>/dev/null || true
fi

(
    cd "$PORTAL_DIR"
    npm run dev -- --port 5173
) &
VITE_PID=$!
echo -e "   ${GREEN}✓ Vue Portal corriendo en ${BOLD}http://localhost:5173${NC} (PID: $VITE_PID)\n"

echo -e "${BOLD}${GREEN}====================================================${NC}"
echo -e "${BOLD}${GREEN}   ¡Todo listo y funcionando!${NC}"
echo -e "   • Backend API : ${BLUE}http://localhost:5000${NC}"
echo -e "   • Frontend    : ${BLUE}http://localhost:5173${NC}"
echo -e "   • Presioná ${YELLOW}Ctrl+C${NC} para detener los servidores web."
echo -e "${BOLD}${GREEN}====================================================${NC}\n"

wait
