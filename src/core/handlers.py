import traceback

from fastapi import HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from src.core.logging import get_logger

logger = get_logger(__name__)

# =============================
#  Глобальные обработчики исключений
# =============================


def register_exception_handlers(app):
    """
    Регистрирует глобальные обработчики исключений для приложения.

    Обрабатывает:
    - HTTPException: ошибки клиентских запросов
    - RequestValidationError: ошибки валидации параметров (422)
    - Exception: все непредвиденные ошибки (500)
    """

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        logger.warning(f"HTTPException: {exc.detail} | Path: {request.url.path}")
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "result": False,
                "error_type": "HTTPException",
                "error_message": exc.detail,
            },
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ):
        logger.warning(f"Validation error at {request.url.path}: {exc.errors()}")
        return JSONResponse(
            status_code=422,
            content={
                "result": False,
                "error_type": "ValidationError",
                "error_message": "Invalid request parameters",
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        logger.error(
            f"Unhandled error at {request.url.path}:\n{traceback.format_exc()}"
        )
        return JSONResponse(
            status_code=500,
            content={
                "result": False,
                "error_type": exc.__class__.__name__,
                "error_message": "Internal server error",
            },
        )
