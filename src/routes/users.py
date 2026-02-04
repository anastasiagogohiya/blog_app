from typing import cast

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.logging import get_logger
from src.core.security import get_current_user
from src.db.session import get_session
from src.models.user import UserModel
from src.schemas.user import (
    FollowDeleteSuccessResponse,
    FollowUserSuccessResponse,
    UserProfileSuccessResponse,
    UserSchema,
)
from src.services.user_service import (
    follow_cancellation,
    follow_user,
    get_another_user_profile,
    get_user_profile,
)

# =============================
# Роутер Пользователей.
# =============================

user_router = APIRouter(prefix="/api/users", tags=["👤 Пользователи"])

logger = get_logger(__name__)


@user_router.post(
    "/{id}/follow",
    status_code=200,
    response_model=FollowUserSuccessResponse,
    summary="👀 Подписка на другого пользователя",
)
async def follow_user_endpoint(
    id: int,
    session: AsyncSession = Depends(get_session),
    current_user: UserModel = Depends(get_current_user),
) -> FollowUserSuccessResponse:
    """
    👀 **Подписывает на другого пользователя**

    ### 🔹 Args:
    - `id`: ID пользователя, на кого хотим подписаться
    - `api-key` (current_user): текущий пользователь

    ### 🔹 Returns (`FollowUserSuccessResponse`)
    """

    logger.debug(f"User id {current_user.id} is trying to follow another user id {id}")
    await follow_user(current_user.id, id, session)
    logger.info(f"User id {current_user.id} now is follower for another user id {id}")
    return FollowUserSuccessResponse(result=True)


@user_router.delete(
    "/{id}/follow",
    status_code=200,
    response_model=FollowDeleteSuccessResponse,
    summary="🗑️ Отписка от другого пользователя",
)
async def follow_cancellation_endpoint(
    id: int,
    session: AsyncSession = Depends(get_session),
    current_user: UserModel = Depends(get_current_user),
) -> FollowDeleteSuccessResponse:
    """
    🗑️ **Удаляет подписку на другого пользователя**

    ### 🔹 Args:
    - `id`: ID пользователя, от которого хотим отписаться
    - `api-key` (current_user): текущий пользователь

    ### 🔹 Returns (`FollowDeleteSuccessResponse`)
    """

    logger.debug(f"User id {current_user.id} is trying to unfollow user id {id}")
    await follow_cancellation(current_user.id, id, session)
    logger.info(f"User id {current_user.id} unfollowed from user id {id}")
    return FollowDeleteSuccessResponse(result=True)


@user_router.get(
    "/me",
    status_code=200,
    response_model=UserProfileSuccessResponse,
    summary="👤 Профиль текущего пользователя",
)
async def get_user_profile_endpoint(
    session: AsyncSession = Depends(get_session), current_user=Depends(get_current_user)
) -> UserProfileSuccessResponse:
    """
    👤 **Возвращает данные профиля текущего пользователя.**

    ### 🔹 Args:
    - `api-key` (current_user): текущий пользователь

    ### 🔹 Returns (`UserProfileSuccessResponse`): профиль пользователя
    """

    logger.debug(f"User id {current_user.id} is trying to get info about himself.")
    user_profile = await get_user_profile(current_user.id, session)
    logger.info(f"User id {current_user.id} got info about his profile.")
    return UserProfileSuccessResponse(result=True, user=cast(UserSchema, user_profile))


@user_router.get(
    "/{id}",
    status_code=200,
    response_model=UserProfileSuccessResponse,
    summary="👤 Профиль другого пользователя",
)
async def get_another_user_profile_endpoint(
    id: int,
    session: AsyncSession = Depends(get_session),
    current_user=Depends(get_current_user),
) -> UserProfileSuccessResponse:
    """
    👤 **Возвращает профиль другого пользователя по ID, включая подписчиков и подписки.**

     ### 🔹 Args:
         - `id`: ID пользователя, чью информацию запрашиваем
         - `api-key` (current_user): текущий пользователь

     ### 🔹 Returns:
         UserProfileSuccessResponse: профиль пользователя
    """

    logger.debug(f"User id {current_user.id} is trying to get info about user {id}")
    user_profile = await get_another_user_profile(current_user.id, id, session)
    logger.info(f"User id {current_user.id} got info about another user profile")
    return UserProfileSuccessResponse(result=True, user=cast(UserSchema, user_profile))
