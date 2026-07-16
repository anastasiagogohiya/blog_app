# Официальный образ Python
FROM python:3.12-slim

# Директория внутри контейнера
WORKDIR /app

# Устанавливаем зависимости
COPY requirements-prod.txt .
RUN pip install --no-cache-dir -r requirements-prod.txt

# Создаем директории для логов и медиа с расширенными правами
RUN mkdir -p /app/logs && chmod 777 /app/logs
RUN mkdir -p /app/media && chmod 777 /app/media

# Копируем файлы приложения из директорий в директорию
COPY src/ ./src/
COPY alembic/ ./alembic/
COPY deploy/entrypoint.sh ./entrypoint.sh
COPY .env.example .env.example

# Запуск контейнера
RUN chmod +x ./entrypoint.sh
ENTRYPOINT ["./entrypoint.sh"]