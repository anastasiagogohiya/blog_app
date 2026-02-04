from typing import AsyncGenerator

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)


# =============================
# Настройка движка, генератора фабрики асинхронных сессий
# =============================


engine = create_async_engine(
    settings.database_url, echo=False
)  # подключаемся к базе, убран шум от Sqlalchemy


# Фабрика асинхронных сессий БД, которая создает новые асинх сессии
SessionFactory = async_sessionmaker(engine, expire_on_commit=False)


def get_session_factory() -> async_sessionmaker:
    """Возвращает готовую фабрику асинхронных сессий базы данных."""
    logger.debug("Session factory initialized")
    return SessionFactory


async def get_session() -> AsyncGenerator[AsyncSession, None]:  # pragma: no cover
    """
    Асинхронный генератор сессий базы данных.
    Commit выполняется после нормального завершения.
    Rollback выполняется при исключении.
    """
    async with SessionFactory() as session:
        try:
            logger.debug("Session opened")
            yield session
            await session.commit()
            logger.debug("Session commited")
        except HTTPException:
            # откатываем транзакцию, но без ERROR и стека (иначе в логах большой вывод ошибки)
            logger.warning("HTTPException in DB session, rolling back")
            await session.rollback()
            raise
        except Exception:
            logger.exception("Session's exception, rolling back")
            await session.rollback()
            raise
