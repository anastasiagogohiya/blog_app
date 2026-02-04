from typing import Any

from fastapi import HTTPException
from sqlalchemy import delete, desc, insert, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.core.logging import get_logger
from src.models import MediaModel, TweetModel
from src.models.associations import followers_table, likes, tweet_media
from src.schemas.post import TweetPostRequest

# =============================
# Сервисы Твитов.
# =============================


logger = get_logger(__name__)


async def create_tweet(
    current_user_id: int, tweet: TweetPostRequest, session: AsyncSession
) -> TweetModel:
    """
        Создает новый твит от имени текущего пользователя.

        Выполняет:
        - создание твита;
        - валидацию переданных media ID;
        - привязку медиафайлов к твиту;
        - сохранение изменений в БД.

        Args:
    current_user_id: ID текущего пользователя.
    tweet: Pydantic-модель TweetPostRequest.
    session: Асинхронная сессия SQLAlchemy.

        Returns:
            Созданный объект TweetModel.

        Raises:
            HTTPException:
                - 400 — если переданы несуществующие или чужие media ID.
    """

    new_tweet = TweetModel(content=tweet.tweet_data, author_id=current_user_id)
    session.add(new_tweet)
    await session.flush()  # получаем ID твита без коммита
    logger.info(f"Tweet {new_tweet.id} created by user {current_user_id}")

    # Проверка и вставка медиа (если есть)
    medias = (
        (
            await session.execute(
                select(MediaModel).where(
                    MediaModel.id.in_(tweet.tweet_media_ids or []),
                    MediaModel.uploader_id == current_user_id,
                )
            )
        )
        .scalars()
        .all()
    )

    if tweet.tweet_media_ids:
        logger.debug(
            f"User {current_user_id} inserted media ids {tweet.tweet_media_ids}"
        )
        if len(medias) != len(tweet.tweet_media_ids):
            logger.warning(
                f"Invalid media ids provided by user {current_user_id}: {tweet.tweet_media_ids}"
            )
            raise HTTPException(status_code=400, detail="Invalid media ids")

        await session.execute(
            insert(tweet_media).values(
                [{"tweet_id": new_tweet.id, "media_id": m.id} for m in medias]
            )
        )
        logger.info(f"Medias {tweet.tweet_media_ids} added to tweet {new_tweet.id}")

    await session.commit()
    return new_tweet


async def get_tweets_list(
    current_user_id: int,
    session: AsyncSession,
) -> list[dict[str, Any]]:
    """
        Возвращает ленту твитов пользователя.

        В ленту входят:
        - твиты текущего пользователя;
        - твиты пользователей, на которых он подписан.

        Твиты сортируются по количеству лайков (по убыванию)
        и ограничены первыми 50 результатами.

        Args:
            current_user_id: ID текущего пользователя.
            session: Асинхронная сессия SQLAlchemy.

        Returns:
    Список твитов в формате, подготовленном для API-ответа.
    """

    stmt = (
        select(TweetModel)
        .outerjoin(
            followers_table, followers_table.c.following_id == TweetModel.author_id
        )
        .options(
            selectinload(TweetModel.author),
            selectinload(TweetModel.media),
            selectinload(TweetModel.liked_by),
        )
        .where(
            or_(
                TweetModel.author_id == current_user_id,  # СВОИ твиты
                followers_table.c.follower_id == current_user_id,  # Твиты фолловеров
            )
        )
        .group_by(TweetModel.id)
        .order_by(
            desc(TweetModel.likes_count), TweetModel.id.desc()
        )  # сортируем по убыванию популярности
    )

    result = await session.execute(stmt)

    tweets_models = result.scalars().all()  # получили данные

    tweets_data = []
    for tweet in tweets_models:
        likes_list = [
            {"user_id": user.id, "name": user.name} for user in tweet.liked_by
        ]

        tweets_data.append(
            {
                "id": tweet.id,
                "content": tweet.content,
                "attachments": [
                    f"/media/{m.id}" for m in tweet.media
                ],  # для фронтэнда, отображение картинок к твиту
                "author": {"id": tweet.author_id, "name": tweet.author.name},
                "likes": likes_list,  # для фронтэнда, отображение лайков
            }
        )

    return tweets_data


async def tweet_cancellation(
    current_user_id: int, id: int, session: AsyncSession
) -> bool:
    """
    Удаляет твит текущего пользователя.

    Args:
        current_user_id: ID текущего пользователя.
        id: ID твита.
        session: Асинхронная сессия SQLAlchemy.

    Returns:
        True, если твит был успешно удалён.

    Raises:
        HTTPException:
            - 404 — если твит или лайк не найдены.
    """

    stmt = (
        delete(TweetModel)
        .where(TweetModel.id == id, TweetModel.author_id == current_user_id)
        .returning(TweetModel.id)
    )

    result = await session.execute(stmt)
    deleted = result.scalars().all()  # список удалённых id

    if not deleted:
        raise HTTPException(status_code=404, detail="Tweet not found")

    await session.commit()
    return True


async def like_creation(current_user_id, id, session: AsyncSession) -> bool:
    """
    Создает лайк для указанного твита от текущего пользователя.

    Лайк не может быть поставлен:
    - несуществующему твиту;
    - собственному твиту;
    - повторно.

    Args:
        current_user_id: ID текущего пользователя.
        id: ID твита.
        session: Асинхронная сессия SQLAlchemy.

    Returns:
        True, если лайк был успешно создан.

    Raises:
        HTTPException:
            - 400 — если твит не найден, принадлежит пользователю
              или лайк уже существует.
    """

    tweet = await session.get(TweetModel, id)

    # Проверка есть ли такой твит
    if not tweet:
        raise HTTPException(status_code=404, detail="Tweet not found")

    # Проверка что не свой твит
    if tweet.author_id == current_user_id:
        raise HTTPException(status_code=403, detail="Cannot like own tweet")

    # Проверка повторного лайка
    stmt = select(likes).where(
        likes.c.tweet_id == id,
        likes.c.user_id == current_user_id,
    )
    result = await session.execute(stmt)

    if result.first():
        raise HTTPException(
            status_code=400,
            detail="Like already exists",
        )

    # Создаём лайк
    await session.execute(
        insert(likes).values(
            tweet_id=id,
            user_id=current_user_id,
        )
    )

    # безопасно увеличиваем счётчик через update при паралельных лайках
    await session.execute(
        update(TweetModel)
        .where(TweetModel.id == id)
        .values(likes_count=TweetModel.likes_count + 1)
    )

    await session.commit()
    return True


async def like_cancellation(
    current_user_id: int, id: int, session: AsyncSession
) -> bool:
    # Проверяем, что твит существует
    tweet = await session.get(TweetModel, id)
    if not tweet:
        raise HTTPException(status_code=404, detail="Tweet not found")

    # Пытаемся удалить лайк
    stmt = (
        delete(likes)
        .where(likes.c.tweet_id == id, likes.c.user_id == current_user_id)
        .returning(likes.c.tweet_id)
    )  # возвращаем удалённые строки

    result = await session.execute(stmt)
    deleted_like = result.scalar()  # None если ничего не удалилось

    if deleted_like is None:
        raise HTTPException(status_code=404, detail="Like not found")

    # безопасно удаляем счётчик через update при паралельных лайках
    await session.execute(
        update(TweetModel)
        .where(TweetModel.id == id)
        .values(likes_count=TweetModel.likes_count - 1)
    )

    await session.commit()
    return True
