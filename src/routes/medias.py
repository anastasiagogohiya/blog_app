from pathlib import Path

import aiofiles
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.core.logging import get_logger
from src.core.security import get_current_user
from src.db.session import get_session
from src.models.user import UserModel
from src.schemas.post import MediaPostSuccessResponse
from src.services.media_service import get_media_serve, medias_upload

# =============================
# Роутер Медиа.
# =============================


media_router = APIRouter(prefix="/api/medias", tags=["📤 Медиа"])
media_serve_router = APIRouter(tags=["Медиа"])  # для получения медиа фронтэндом


logger = get_logger(__name__)


@media_router.post(
    "",
    status_code=201,
    response_model=MediaPostSuccessResponse,
    summary="📤 Загрузка медиафайлов.",
)
async def medias_upload_endpoint(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_session),
    current_user: UserModel = Depends(get_current_user),
) -> MediaPostSuccessResponse:
    """
    📤 **Загружает медиафайл**

    ### 🔹 Args:
            - `api-key` (current_user): текущий пользователь
            - `file`: медиафайл

    ### 🔹 Returns:
        - `MediaPostSuccessResponse`
    """
    logger.debug(f"User {current_user.id} is trying to upload media: {file.filename}")

    media = await medias_upload(current_user.id, file, session)
    logger.info(
        "Медиа успешно загружено: %s (внутреннее имя файла: %s) пользователем %s, id медиа %s",
        file.filename,
        media.file_path,
        current_user.id,
        media.id,
    )

    return MediaPostSuccessResponse(result=True, media_id=media.id)


@media_serve_router.get("/{media_id}")
async def get_media_serve_endpoint(
    media_id: int, session: AsyncSession = Depends(get_session)
):
    """
    Отдаёт медиафайл по его ID.
    ### Параметры:
    - `media_id` (int): ID медиафайла в базе данных.

    ### Возвращает:
    - Асинхронный потоковый ответ (`StreamingResponse`) с файлом.

    ### Ошибки:
    - 400: Некорректный путь к файлу
    - 404: Медиа не найдено"""

    file_path, media_type, ext = await get_media_serve(media_id, session)

    # Проверка безопасности пути
    upload_dir = Path(settings.upload_dir).resolve()
    if not file_path.resolve().is_relative_to(upload_dir):
        raise HTTPException(status_code=400, detail="Invalid file path")

    # Асинхронный стриминг
    async def generator():
        async with aiofiles.open(file_path, "rb") as f:
            while True:
                chunk = await f.read(1024 * 1024)
                if not chunk:
                    break
                yield chunk

    return StreamingResponse(generator(), media_type=media_type)
