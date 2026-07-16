#!/bin/bash
set -e

# Ожидание PostgreSQL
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

# Создание .env
if [ ! -f .env ]; then
    echo "No .env file found. Creating from .env.example..."
    cp .env.example .env
    echo ".env created successfully!"
fi

# Проверяем структуру
echo "Checking alembic structure..."
ls -la /app/alembic/
ls -la /app/alembic/versions/

# Убеждаемся, что есть env.py в корне alembic
if [ ! -f /app/alembic/env.py ]; then
    echo "❌ ERROR: alembic/env.py not found!"
    exit 1
fi

# Убеждаемся, что есть папка versions
mkdir -p /app/alembic/versions
touch /app/alembic/versions/__init__.py
chmod -R 777 /app/alembic

# Проверяем, видит ли Alembic таблицы
echo "Checking metadata..."
export PYTHONPATH=/app
python -c "
import sys
sys.path.insert(0, '/app')
from src.db.base import Base
print('Tables in metadata:')
for table in sorted(Base.metadata.tables.keys()):
    print(f'  - {table}')
print(f'Total: {len(Base.metadata.tables)} tables')
"

# Очищаем старые миграции
echo "Cleaning old migrations..."
rm -f /app/alembic/versions/*.py
touch /app/alembic/versions/__init__.py

# Создаем миграцию
echo "Creating migration..."
cd /app
alembic -c /app/alembic/alembic.ini revision --autogenerate -m "initial_migration"

# Проверяем создание миграции
if [ -z "$(ls -A /app/alembic/versions/*.py 2>/dev/null | grep -v __init__)" ]; then
    echo "❌ No migration file created!"
    exit 1
fi

echo "✅ Migration created: $(ls /app/alembic/versions/*.py | grep -v __init__)"

# Применяем миграции
echo "Applying migrations..."
alembic -c /app/alembic/alembic.ini upgrade head

# Заливка данных
echo "Seeding demo data..."
export PYTHONPATH=/app
python -c "
import asyncio
import sys
sys.path.insert(0, '/app')
from src.db.seed_users import seed_users
asyncio.run(seed_users())
"
echo "✅ Users seeded successfully!"

# Запуск FastAPI
echo "Starting FastAPI application..."
exec uvicorn src.main:app --host 0.0.0.0 --port 8000