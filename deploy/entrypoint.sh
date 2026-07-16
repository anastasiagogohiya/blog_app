#!/bin/bash

# Устанавливаем режим "exit on error"
set -e

# Ожидание PostgreSQL до 30 секунд.
echo "Waiting for PostgreSQL..."
for i in {1..30}; do
  if timeout 1 bash -c 'cat < /dev/null > /dev/tcp/db/5432' 2>/dev/null; then
    echo "PostgreSQL ready!"
    break
  fi
  echo "Waiting for PostgreSQL... ($i/30)"
  sleep 1
done


cd /app

mkdir -p /app/alembic/versions
chmod 777 /app/alembic/versions


# Автомиграция Алембик
if [ ! "$(ls -A alembic/versions/ 2>/dev/null)" ]; then
  echo "No migrations found. Creating initial migration..."
  alembic -c alembic/alembic.ini revision --autogenerate -m "auto-initial-$(date +%Y%m%d-%H%M%S)"
  echo "Migration created: $(ls alembic/versions/)"
else
  echo "Migrations exist: $(ls alembic/versions/)"
fi


# Запуск миграций Alembic
echo "Running Alembic migrations..."
cd /app && alembic -c /app/alembic/alembic.ini upgrade head


echo "Seeding demo data..."
cd /app
export PYTHONPATH=/app
python -c "
import asyncio
import sys
sys.path.insert(0, '/app')
from src.db.seed_users import seed_users
asyncio.run(seed_users())
"
echo "Users seeded successfully!"

# Запуск FastAPI
echo "Starting FastAPI application..."
cd /app && exec uvicorn src.main:app --host 0.0.0.0 --port 8000