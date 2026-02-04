from io import BytesIO
from pathlib import Path

import pytest

from src.models.media import MediaModel
from src.services.media_service import MAX_FILE_SIZE

# ========================
# Тесты создания загрузки медиа
# ========================


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "filename, content_type, size, expected_status, result",
    [
        ("image.jpg", "image/jpeg", 1024, 201, True),
        ("image.png", "image/png", 1024, 201, True),
        ("image.gif", "image/gif", 512, 201, True),
        ("image.txt", "image/jpeg", 1024, 400, False),
        ("image.pdf", "image/jpeg", 1024, 400, False),
        ("image.jpg", "text/plain", 1024, 400, False),
        ("image.png", "application/pdf", 1024, 400, False),
        ("", "image/jpeg", 1024, 422, False),
        ("big_image.jpg", "image/jpeg", MAX_FILE_SIZE + 1, 413, False),
    ],
)
async def test_medias_upload(
    authorized_client_first,
    tmp_path,
    monkeypatch,
    filename,
    content_type,
    size,
    expected_status,
    result,
):
    """
    Тестируем загрузку медиа файлов с различными расширениями, типами контента и размерами.

    Проверяем:
    - Статус код ответа
    - Поле "result" в ответе
    - Для успешных загрузок (201) проверяем наличие media_id
    """
    fake_file = BytesIO(b"a" * size)

    post_response = await authorized_client_first.post(
        "/api/medias", files={"file": (filename, fake_file, content_type)}
    )

    assert post_response.status_code == expected_status
    data = post_response.json()
    print(data)
    assert data["result"] is result

    # Дополнительно можно проверять media_id только для успешных загрузок
    if expected_status == 201:
        assert "media_id" in data
        assert isinstance(data["media_id"], int)


@pytest.mark.asyncio
async def test_get_media(authorized_client_first, tmp_path, monkeypatch, created_media):
    """
    Проверяем, что загруженный медиа файл доступен через GET по media_id.
    """
    media_id = created_media
    response = await authorized_client_first.get(f"/media/{media_id}")
    assert response.status_code == 200
    assert response.content == b"test data"


@pytest.mark.asyncio
async def test_get_media_not_found(
    authorized_client_first,
    tmp_path,
    monkeypatch,
):
    """
    Проверяем корректную обработку запроса на несуществующее медиа.
    """
    response = await authorized_client_first.get("/media/999999")

    assert response.status_code == 404
    data = response.json()
    assert data["result"] is False
    assert data["error_message"] == "Media not found"


@pytest.mark.asyncio
async def test_missing_media(
    authorized_client_first, tmp_path, monkeypatch, created_media, async_session
):
    """
    Проверяем наличие созданного медиа в базе и его фактический файл на диске.
    """
    media_id = created_media  # получаем id медиа созданного в фикстуре медиа

    media = await async_session.get(MediaModel, media_id)  # по id находим объект
    print(f"🔍 media.file_path = {media.file_path!r}")  # ← ДОБАВЬ ЭТО
    print(f"🔍 Path(media.file_path).exists() = {Path(media.file_path).exists()}")

    assert media is not None

    file_path = Path(media.file_path)

    assert file_path.exists()
