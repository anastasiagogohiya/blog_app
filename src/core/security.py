from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.logging import get_logger
from src.db.session import get_session
from src.models.user import UserModel

logger = get_logger(__name__)


# =============================
# Валидация api-key пользователя (входит в обязательный заголовок HTTP запроса)
# =============================


async def get_current_user(
    api_key: str = Header(alias="api-key"),
    session: AsyncSession = Depends(get_session),
) -> UserModel:
    """
    Проверяет переданный API ключ и возвращает пользователя из БД.
    Args:
        api_key (str): API ключ из заголовка "api-key"
        session (AsyncSession): асинхронная сессия базы данных
    Returns:
        UserModel: объект пользователя с данным api_key
    Raises:
        HTTPException: 401, если api_key неверный
    """

    req = select(UserModel).where(UserModel.api_key == api_key)
    result = await session.execute(req)
    user = result.scalar_one_or_none()

    if not user:
        logger.warning(f"Wrong API key: {api_key}")
        raise HTTPException(status_code=401, detail="Wrong API key")

    return user
