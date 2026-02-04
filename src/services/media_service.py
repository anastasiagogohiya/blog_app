import os
import uuid
from pathlib import Path
from typing import Final, Tuple

import aiofiles
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.config import settings
from src.core.logging import get_logger
from src.models.media import MediaModel

# =============================
# Сервисы Медиафайлов.
# =============================


logger = get_logger(__name__)

ALLOWED_CONTENT_TYPES: Final[set[str]] = {
    "image/jpeg",
    "image/png",
    "image/gif",
}

ALLOWED_EXTENSIONS: Final[set[str]] = {
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
}

CHUNK_SIZE: Final[int] = 1024 * 1024  # 1 MB
MAX_FILE_SIZE: Final[int] = 10 * 1024 * 1024  # 10 MB


async def medias_upload(
    current_user_id: int, file: UploadFile, session: AsyncSession
) -> MediaModel:
    """
    Загружает медиафайл, проверяет тип, расширение и размер,
    сохраняет на диск и создаёт запись в базе данных.

    Возвращает:
    - `MediaModel`: объект медиа из базы данных после сохранения.

    Исключения:
    - HTTPException 400: Неподдерживаемый тип или расширение файла.
    - HTTPException 413: Файл слишком большой.
    """
    # Проверка content-type
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Invalid file type")

    # Проверка расширения
    if file.filename is None:
        raise ValueError("Filename is missing")
    _, ext = os.path.splitext(file.filename)
    ext = ext.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Invalid file extension")

    upload_path = Path(settings.upload_dir)
    upload_path.mkdir(parents=True, exist_ok=True)

    filename = f"{uuid.uuid4()}{ext}"
    file_path = upload_path / filename

    # Потоковая запись с лимитом размера
    total_size = 0
    try:
        async with aiofiles.open(file_path, "wb") as out_file:
            while True:
                chunk = await file.read(CHUNK_SIZE)
                if not chunk:
                    break
                total_size += len(chunk)
                if total_size > MAX_FILE_SIZE:
                    raise HTTPException(status_code=413, detail="File too large")
                await out_file.write(chunk)
    except HTTPException:
        raise
    finally:
        await file.close()  # Гарантированно закрываем

    # Создание записи в БД
    media = MediaModel(file_path=str(file_path), uploader_id=current_user_id)
    session.add(media)
    await session.commit()
    await session.refresh(media)
    return media


async def get_media_serve(
    media_id: int, session: AsyncSession
) -> Tuple[Path, str, str]:
    media = await session.get(MediaModel, media_id)
    if not media:  # если нет в БД
        raise HTTPException(404, "Media not found")

    file_path = Path(media.file_path)
    if not file_path.exists():
        logger.error(
            f"Media exists in DB but file is missing: id={media_id}, path={media.file_path}"
        )
        raise HTTPException(404, "Media not found")

    ext = file_path.suffix.lower()
    mime_types = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".gif": "image/gif",
    }
    media_type = mime_types.get(ext, "image/jpeg")
    return file_path, media_type, ext
