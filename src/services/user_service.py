from typing import Optional

from fastapi import HTTPException
from sqlalchemy import Insert, delete, insert, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.models.user import UserModel, followers_table

# =============================
# Сервисы Пользователей.
# =============================


async def follow_user(current_user_id: int, id: int, session: AsyncSession) -> bool:
    """
    Подписка текущего пользователя на другого пользователя.

    Args:
        current_user_id (int): ID пользователя, который подписывается
        id (int): ID пользователя, на которого подписываются
        session (AsyncSession): асинхронная сессия SQLAlchemy

    Raises:
        HTTPException: если пользователь не найден, пытается подписаться на себя или уже подписан

    Returns:
        bool: True, если подписка успешно создана
    """
    # Проверяем что пользователь фолловит существующего пользователя.
    id_exists = await session.get(UserModel, id)
    if not id_exists:
        raise HTTPException(status_code=404, detail="User not found")

    # Проверяем что пользователь не подписывается на себя же.
    if id == current_user_id:
        raise HTTPException(status_code=400, detail="You cannot follow yourself")

    # Проверяем может пользователь уже подписан на человека
    stmt_select = select(followers_table).where(
        followers_table.c.follower_id == current_user_id,
        followers_table.c.following_id == id,
    )
    result = await session.execute(stmt_select)
    follow_exists = result.scalars().first()
    if follow_exists:
        raise HTTPException(status_code=400, detail="User already follows this user")

    # Подписываемся
    stmt_insert = insert(followers_table).values(
        follower_id=current_user_id, following_id=id
    )
    await session.execute(stmt_insert)
    await session.commit()

    return True


async def follow_cancellation(
    current_user_id: int, id: int, session: AsyncSession
) -> bool:
    """
    Отписка текущего пользователя от другого пользователя.

    Args:
        current_user_id (int): ID пользователя, который отписывается
        id (int): ID пользователя, от которого отписываются
        session (AsyncSession): асинхронная сессия SQLAlchemy

    Raises:
        HTTPException: если пользователь не найден или текущий пользователь не подписан на него

    Returns:
        bool: True, если отписка успешно выполнена
    """
    # Проверяем что пользователь существует
    id_exists = await session.get(UserModel, id)
    if not id_exists:
        raise HTTPException(status_code=404, detail="User not found")

    # Проверяем что пользователь подписан на этого пользователя
    stmt_select = select(followers_table).where(
        followers_table.c.follower_id == current_user_id,
        followers_table.c.following_id == id,
    )
    result = await session.execute(stmt_select)
    follow_exists = result.scalars().first()
    if not follow_exists:
        raise HTTPException(status_code=404, detail="User not follows this user")

    # Удаляем подписку
    stmt_delete = delete(followers_table).where(
        followers_table.c.follower_id == current_user_id,
        followers_table.c.following_id == id,
    )
    await session.execute(stmt_delete)
    await session.commit()

    return True


async def get_user_profile(
    current_user_id: int, session: AsyncSession
) -> Optional[UserModel]:
    """
    Получение профиля текущего пользователя с подписчиками и подписками.

    Args:
        current_user_id (int): ID текущего пользователя
        session (AsyncSession): асинхронная сессия SQLAlchemy

    Returns:
        Optional[UserModel]: объект пользователя с загруженными followers и following,
                             None если пользователь не найден
    """
    stmt = (
        select(UserModel)
        .options(
            selectinload(UserModel.followers),
            selectinload(UserModel.following),
        )
        .where(UserModel.id == current_user_id)
    )
    result = await session.execute(stmt)
    user_profile = result.scalars().first()
    return user_profile


async def get_another_user_profile(
    current_user_id: int, id: int, session: AsyncSession
) -> UserModel:
    """
    Получение профиля другого пользователя с подписчиками и подписками.

    Args:
        current_user_id (int): ID текущего пользователя (для контекста, проверки прав)
        id (int): ID пользователя, чей профиль нужно получить
        session (AsyncSession): асинхронная сессия SQLAlchemy

    Raises:
        HTTPException: если пользователь с указанным ID не найден

    Returns:
        UserModel: объект пользователя с загруженными followers и following
    """
    stmt = (
        select(UserModel)
        .options(
            selectinload(UserModel.followers),
            selectinload(UserModel.following),
        )
        .where(UserModel.id == id)
    )
    result = await session.execute(stmt)
    user_profile = result.scalars().first()
    if not user_profile:
        raise HTTPException(status_code=404, detail="No such user")
    return user_profile
