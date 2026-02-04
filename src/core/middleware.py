import os

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from slowapi.util import get_remote_address
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from src.core.config import settings

# =============================
# Middleware безопасности, rate limit
# =============================


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware для добавления HTTP-заголовков безопасности.

    Используется для:
    - защиты от XSS, clickjacking и MIME-sniffing
    - ограничения источников загрузки ресурсов (CSP)
    - принудительного использования HTTPS
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        response: Response = await call_next(request)  # вызываем роутер

        # Добавляем заголовки к ответу
        # Для Swagger разрешаем загрузку ресурсов с CDN
        if (
            "/docs" in request.url.path
            or "/openapi.json" in request.url.path
            or "/redoc" in request.url.path
        ):
            response.headers["Content-Security-Policy"] = (
                "default-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "img-src 'self' data: https:; font-src 'self' https://cdn.jsdelivr.net"
            )
        else:  # для фронтэнда VUE.JS разрешаем AJAX запросы (без перезагрузки страницы)
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "  # загрузка со своего домена
                "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "  # Vue.js скрипты
                "style-src 'self' 'unsafe-inline'; "  # CSS
                "connect-src 'self' ws: wss: http: https:; "  # AJAX
                "img-src 'self' data: https: blob:; "  # Картинки твитов
                "font-src 'self' https: data:; "  # Шрифты
                "media-src 'self' https: blob:;"  # Видео/аудио
                "object-src 'none';"
            )

        # Остальные заголовки (оставляем как есть)
        response.headers["X-Content-Type-Options"] = (
            "nosniff"  # отключаем ф-цию браузера по распознаванию типа файла
        )
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
        response.headers["Permissions-Policy"] = (
            "geolocation=(), microphone=(), camera=()"
        )

        return response  # Отправляем браузеру


def rate_limiter(app: FastAPI) -> None:
    """Инициализация rate limiter."""

    if os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "false":
        return

    # глобальный лимитер
    limiter = Limiter(
        key_func=get_remote_address,
        default_limits=["200/minute"],
        storage_uri="memory://",
    )

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]

    app.add_middleware(SlowAPIMiddleware)


def register_security_middlewares(app: FastAPI) -> None:
    """Регистрация всех middleware безопасности и CORS."""

    # Rate limiting
    rate_limiter(app)

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,  # Cookies + Authorization
        allow_methods=["*"],  # GET, POST, PUT, DELETE
        allow_headers=["*"],  # Любые заголовки
        expose_headers=["Content-Length"],
    )

    # Security headers
    app.add_middleware(SecurityHeadersMiddleware)
