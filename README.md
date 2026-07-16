
<p align="center">
  <img src="assets/banner.jpg" width="800" alt="Microblog Banner">
</p>

<p align="center">
  <span style="font-size: 20px;"><em>Микроблог-приложение для публикации сообщений и взаимодействия пользователей</em></span><br/>
  <span style="font-size: 16px;"><em>Сервис микроблогов: <strong>твиты, лайки, подписки, медиа, профили</strong></em></span>
</p>


<div align="center">
  <img src="https://img.shields.io/badge/Python-3.11-blue?logo=python&logoColor=white" alt="Python 3.11">
  <img src="https://img.shields.io/badge/FastAPI-Backend-green?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/PostgreSQL-Database-blue?logo=postgresql&logoColor=white" alt="PostgreSQL">
  <img src="https://img.shields.io/badge/Alembic-Migrations-orange" alt="Alembic">
  <img src="https://img.shields.io/badge/Docker-Container-blueviolet?logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/Tests-98%25_coverage-brightgreen" alt="Tests">
  <img src="https://img.shields.io/badge/Security-RateLimit_XSS_CSP-red" alt="Security">
  <img src="https://img.shields.io/badge/Frontend-HTML,CSS,JS-yellow" alt="Frontend">
</div>

## ✨ Функционал

- 📝 Публикация твитов c медиа и без, удаление твитов
- ❤️ Лайки
- 👥 Подписки и отписки от пользователей
- 👤 Просмотр профилей пользователей
- 📰 Лента твитов

## 🖥 Интерфейс

<p align="center">
  <img src="assets/profile.png" width="800" alt="Профиль пользователя">
</p>

<br>

<p align="center">
  <img src="assets/post_tweet.gif" width="800" alt="Публикация твита">
</p>

<br>

<p align="center">
  <img src="assets/like.gif" width="800" alt="Лайк">
</p>

## 🚀 Требования к запуску приложения

### 📦 Требования
Проверьте версии инструментов:
```bash
docker --version
docker compose version
```

### Приложение тестировалось на версиях:
Docker 29.1.5
Docker Compose 5.0.2

### Быстрый запуск за 2 минуты
```bash
git clone https://github.com/anastasiagogohiya/blog_app.git
cd blog_app
docker compose up -d
```

При выполнении команды docker-compose up -d автоматически:
- Поднимается PostgreSQL(.env не нужен!, переменные в docker-compose.yml)
- Применяются миграции Alembic
- Создаются таблицы БД
- Загружаются тестовые пользователи
- Запускается FastAPI через uvicorn


### URL в браузере
[http://127.0.0.1:8000](http://127.0.0.1:8000) *(доступно после запуска Docker контейнера)*

## 👥 Тестовые пользователи

Для тестирования доступны следующие пользователи:
- **Test** → API Key: `test`
- **Brad** → API Key: `k101`
- **Jennifer** → API Key: `k102`
- **Ilon** → API Key: `k103`


### ❗ Возможные проблемы
Если приложение не запускается:
- Проверьте логи:
docker compose logs

- Если порт 8000 занят:
измените порт в docker-compose.yml
Можно открыть файл по ссылке [docker-compose.yaml](./docker-compose.yml)

### Проверка работы приложения
Просмотр живых логов:
```bash
docker compose logs -f api
```
Проверка созданных таблиц в базе данных:
```bash
docker compose exec db psql microblog -U postgres -c "\dt"
```

### Документация
Swagger — [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) *(доступно после запуска Docker контейнера)*  
ReDoc — [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc) *(доступно после запуска Docker контейнера)*


---
## 🧪 Тестирование, запуск тестов
```bash
pytest tests/ -v --cov=src --cov-report=html --cov-report=term-missing
```
Покрытие тестами: **98%**

---
## 🧹 Проверка качества кода
- black — форматирование кода
- ruff — линтинг и проверка стиля
- mypy — проверка типов

### Запуск проверок
```bash
black .
ruff check .
mypy .
```

### Endpoints в приложении (скриншоты из Swagger)
<p>
  <img src="assets/Твиты.png" width="500" alt="Твиты">
</p>

<p>
  <img src="assets/Пользователи.png" width="500" alt="Пользователи">
</p>


### Логи в приложении
Помимо живых логов, после запуска эндпоинтов можно посмотреть логи
также в папке /logs/app.log

## Архитектура, слои проекта
Подробное описание архитектуры в файле [ARCHITECTURE.md](./ARCHITECTURE.md)
Краткая структура проекта:

```text
microblogging_service/
├── src/                # Основной код приложения
│   ├── main.py         # Точка входа, конфигурация FastAPI
│   ├── routes/         # HTTP-эндпоинты (пользователи, твиты, медиа)
│   ├── services/       # Бизнес-логика (пользователи, подписки, твиты, медиа)
│   ├── core/           # Конфигурация, логирование, безопасность, валидация
│   ├── db/             # Подключение к БД, фабрика сессий, базовый класс
│   ├── models/         # ORM-модели SQLAlchemy
│   └── schemas/        # Pydantic-схемы для запросов и ответов
├── tests/              # Тесты (pytest), покрытие ~98%
├── logs/               # Логи приложения
├── media/              # Хранение загруженных медиа-файлов
├── alembic/            # Миграции базы данных
├── deploy/             # Docker/деплой-конфигурации
├── docker-compose.yml  # Поднятие всех сервисов
├── requirements-*.txt  # Зависимости (dev/prod)
├── pyproject.toml      # Настройки линтеров и инструментов
└── README.md и др.     # Документация (ARCHITECTURE.md, ТЗ и т.д.)

```

---
## 🛠 Технологии
- Python 3.11
- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- Docker
- Pytest

---
## ⭐ Уникальная особенность проекта:
- Полноценный backend на FastAPI с фронтендом, работающим через API
- Архитектура, приближенная к реальному production-приложению
- Чёткое разделение слоёв (HTTP / Services / Infrastructure / Models)  
- Высокое покрытие тестами (**98% покрытие pytest**)
- Контейнеризация и масштабируемость через Docker
- Реализованные механизмы безопасности (Rate Limit, CSP, XSS защита и др.)

---
## ⚡ Сложности, с которыми пришлось столкнуться
- Интеграция фронтенда и бэкенда.
- Загрузка файлов и тестирование в тестовой БД требовали настройки окружения и переработки тестов.
- Приходилось много раз менять структуру и связи таблиц для обеспечения корректной работы.
- Доработка тестов для полного покрытия и стабильной работы с тестовой базой.
- Исправление кода защиты, так как при подключении к защите, приложение падало.
- Проблемы с прогрузкой фронтэнда, PyCharm и недоступностью библиотек затрудняли настройку проекта.
- Многократное переписывание кода сборки Docker для правильной работы приложения.
- Многократное переписывание кода для соблюдения принципов clean code, PEP8 и best practices.