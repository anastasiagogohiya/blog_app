from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from src.core.handlers import register_exception_handlers
from src.core.logging import configure_logging, get_logger
from src.core.middleware import register_security_middlewares
from src.db.session import engine
from src.routes.medias import media_router, media_serve_router
from src.routes.posts import tweet_router
from src.routes.users import user_router

# =============================
# Общая конфигурация приложения FastAPI
# =============================


logger = get_logger(__name__)

# конфигурация путей для статических файлов и шаблонов
BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
templates = Jinja2Templates(directory=TEMPLATES_DIR)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Жизненный цикл приложения"""
    logger.info("Starting application...")
    yield
    logger.info("Shutting down application...")
    await engine.dispose()  # для освобождения ресурса
    logger.info("Database engine disposed")


def create_app() -> FastAPI:
    """Фабрика приложений"""
    configure_logging()
    logger.debug("Logging configured")
    app = FastAPI(
        lifespan=lifespan,
        title="Сервис микроблогов (аналог Twitter)",
        description="""
            Бэкенд корпоративного сервиса микроблогов с функционалом:
            - 📝 Создание и удаление твитов с медиа и без
            - 👤 Получение ленты твитов: своих и на кого есть подписка
            - 👍 Создание и удаление лайков на твиты
            - 📤 Загрузка медиафайлов (изображения)
            - 📰 Подписка на других пользователей, отписка
            - 👤 Просмотр своего профиля и профиля других пользователей
            """,
        openapi_tags=[
            {"name": "📝 Твиты", "description": "Создание, удаление, лента, лайки"},
            {"name": "👤 Пользователи", "description": "Профиль, подписки"},
            {"name": "📤 Медиа", "description": "Загрузка медиафайлов"},
        ],
    )

    register_security_middlewares(app)  # подключаем защиту

    # Присоединяем статические файлы из папок
    app.mount("/src/static", StaticFiles(directory="src/static"), name="frontend")
    app.mount("/css", StaticFiles(directory=STATIC_DIR / "css"), name="css")
    app.mount("/js", StaticFiles(directory=STATIC_DIR / "js"), name="js")
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    # роуты
    app.include_router(
        media_serve_router, prefix="/media", include_in_schema=False
    )  # маршрут для отдачи медиафайлов фронтенду
    app.include_router(media_router)
    app.include_router(tweet_router)
    app.include_router(user_router)

    # Главная страница сайта, (убрали из swagger)
    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    async def index(request: Request) -> HTMLResponse:
        return templates.TemplateResponse("index.html", {"request": request})

    # Отдача фронтэнду файла index.html для всех путей.
    @app.get("/{full_path:path}", response_class=HTMLResponse, include_in_schema=False)
    async def vue_spa(request: Request, full_path: str) -> HTMLResponse:
        if full_path.startswith(("api/", "docs", "redoc", ".well-known", "media/")):
            raise HTTPException(status_code=404)
        return templates.TemplateResponse("index.html", {"request": request})

    register_exception_handlers(app)  # подключили глобальные обработчики

    return app


app = create_app()
