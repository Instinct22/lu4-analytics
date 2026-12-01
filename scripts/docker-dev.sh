#!/bin/bash
# Локальный Docker: сборка и обновление из исходников (Linux/macOS).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

CMD="${1:-up}"

if ! command -v docker &>/dev/null; then
  echo "Docker не найден." >&2
  exit 1
fi

if [ ! -f .env ]; then
  cp .env.example .env
  echo "Создан .env из .env.example"
fi

if [ ! -d data/wiki/library ]; then
  echo "Ошибка: нет data/wiki/library" >&2
  exit 1
fi

case "$CMD" in
  up)
    echo "=== Сборка и запуск локального стека ==="
    docker compose up -d --build --wait
    published_address="$(docker compose port nginx 80)"
    HTTP_PORT="${published_address##*:}"
    echo ""
    echo "  Приложение:  http://localhost:${HTTP_PORT}"
    echo "  API docs:    http://localhost:${HTTP_PORT}/api/docs"
    echo "  Логин:       admin / admin123"
    echo ""
    echo "  Backend с hot-reload. После правок UI: bash scripts/docker-dev.sh frontend"
    ;;
  update)
    docker compose build frontend backend
    docker compose up -d frontend backend
    ;;
  frontend)
    docker compose build frontend
    docker compose up -d frontend
    ;;
  backend)
    docker compose build backend
    docker compose up -d backend
    ;;
  dev)
    docker compose --profile dev up -d --build
    echo "  UI hot-reload: http://localhost:5173"
    ;;
  down)
    docker compose --profile dev down
    ;;
  logs)
    docker compose logs -f backend frontend
    ;;
  ps)
    docker compose ps
    ;;
  *)
    echo "Usage: bash scripts/docker-dev.sh [up|update|frontend|backend|dev|down|logs|ps]" >&2
    exit 1
    ;;
esac
