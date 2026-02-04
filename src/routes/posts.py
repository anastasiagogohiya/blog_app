from typing import List, cast

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.logging import get_logger
from src.core.security import get_current_user
from src.db.session import get_session
from src.models.user import UserModel
from src.schemas.post import (
    AuthorSchema,
    LikeDeleteSuccessResponse,
    LikePostSuccessResponse,
    LikeResponse,
    TweetDeleteSuccessResponse,
    TweetGetSuccessResponse,
    TweetPostRequest,
    TweetPostResponse,
    TweetResponse,
)
from src.services.post_service import (
    create_tweet,
    get_tweets_list,
    like_cancellation,
    like_creation,
    tweet_cancellation,
)

# =============================
# Роутер Твитов.
# =============================


tweet_router = APIRouter(prefix="/api/tweets", tags=["📝 Твиты"])

logger = get_logger(__name__)


@tweet_router.post(
    "",
    status_code=201,
    response_model=TweetPostResponse,
    summary="📝 Создание твита",
)
async def create_tweet_endpoint(
    tweet: TweetPostRequest,
    session: AsyncSession = Depends(get_session),
    current_user: UserModel = Depends(get_current_user),
) -> TweetPostResponse:
    """
    📝 **Создает новый твит с прикреплением id медиафайлов или без.**

    ### 🔹 Args (`TweetPostRequest`):
    - `api-key` (current_user): текущий пользователь
    - `tweet_data` — текст твита
    - `tweet_media_ids` — список ID медиафайлов (опционально)

    ### 🔹 Returns (`TweetPostResponse`)
    """

    logger.debug(f"User {current_user.id} is creating a new tweet")
    new_tweet = await create_tweet(current_user.id, tweet, session)
    logger.debug(f"Tweet {new_tweet.id} created succesfully.")
    return TweetPostResponse(result=True, tweet_id=new_tweet.id)


@tweet_router.get(
    "",
    status_code=200,
    response_model=TweetGetSuccessResponse,
    summary="📰 Лента твитов (свои + подписки)",
)
async def get_tweets_list_endpoint(
    session: AsyncSession = Depends(get_session),
    current_user: UserModel = Depends(get_current_user),
) -> TweetGetSuccessResponse:
    """
    📰 **Получение ленты твитов**
    ### 🔹 Args:
    - `api-key` (current_user): текущий пользователь
    ### 🔹 Returns (`TweetGetSuccessResponse`)

    """
    logger.debug(f"User {current_user.id} is trying to get tweets feed.")
    tweets_data = await get_tweets_list(current_user.id, session)
    logger.info(f"Returned {len(tweets_data)} tweets for user {current_user.id}")
    return TweetGetSuccessResponse(
        result=True, tweets=cast(List[TweetResponse], tweets_data)
    )


@tweet_router.delete(
    "/{id}",
    status_code=200,
    response_model=TweetDeleteSuccessResponse,
    summary="🗑️ Удаление твита.",
)
async def tweet_cancellation_endpoint(
    id: int,
    session: AsyncSession = Depends(get_session),
    current_user: UserModel = Depends(get_current_user),
) -> TweetDeleteSuccessResponse:
    """
    🗑️ **Удаляет твит по id**

    ### 🔹 Args:
    - `id`: ID твита для удаления
    - `api-key` (current_user): текущий пользователь

    ### 🔹 Returns (`TweetDeleteSuccessResponse`)
    """

    logger.debug(f"User {current_user.id} is trying to delete tweet {id}")
    await tweet_cancellation(current_user.id, id, session)
    logger.info(f"User {current_user.id} deleted tweet")
    return TweetDeleteSuccessResponse(result=True)


@tweet_router.post(
    "/{id}/likes",
    status_code=201,
    response_model=LikePostSuccessResponse,
    summary="👍 Лайки твита",
)
async def like_creation_endpoint(
    id: int,
    session: AsyncSession = Depends(get_session),
    current_user: UserModel = Depends(get_current_user),
) -> LikePostSuccessResponse:
    """
    👍 **Поставить лайк твиту**

    ### 🔹 Args:
    - `id`: ID твита, который лайкаем
    - `api-key` (current_user): текущий пользователь

    ### 🔹 Returns (`LikePostSuccessResponse`)
    """

    logger.debug(f"User {current_user.id} is trying to like tweet {id}")
    await like_creation(current_user.id, id, session)
    logger.info(f"User {current_user.id} liked tweet {id}")

    return LikePostSuccessResponse(result=True)


@tweet_router.delete(
    "/{id}/likes",
    status_code=200,
    response_model=LikeDeleteSuccessResponse,
    summary="❌ Удаление лайка",
)
async def like_cancellation_endpoint(
    id: int,
    session: AsyncSession = Depends(get_session),
    current_user: UserModel = Depends(get_current_user),
) -> LikeDeleteSuccessResponse:
    """
    ❌ **Удаление лайка твита**

    ### 🔹 Args:
    - `id`: ID твита, лайк которого нужно удалить
    - `api-key` (current_user): текущий пользователь

    ### 🔹 Returns (`LikeDeleteSuccessResponse`)
    """

    logger.debug(f"User {current_user.id} is trying to delete like {id}")
    await like_cancellation(current_user.id, id, session)
    logger.info(f"User {current_user.id} deleted like")
    return LikeDeleteSuccessResponse(result=True)
