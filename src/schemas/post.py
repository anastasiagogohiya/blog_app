from datetime import datetime
from typing import Any, List

from pydantic import BaseModel, ConfigDict, Field, conint, conlist, field_validator

# =============================
# Схемы Твитов и Медиа.
# =============================


class BaseSchema(BaseModel):
    """Базовая схема для сериализации ORM в JSON.
    Все схемы наследуются от BaseSchema.
    Автоматически запрещает лишние поля и очищает строки от пробелов.
    """

    model_config = ConfigDict(from_attributes=True, extra="forbid")

    @field_validator("*", mode="before")
    @classmethod
    def strip_strings(cls, v: Any) -> Any:
        """Автоматическая очистка строк от лишних пробелов"""
        if isinstance(v, str):
            return v.strip()
        return v


# ---------------- POST твита ----------------


class TweetPostRequest(BaseSchema):
    """
    Схема запроса для создания твита.

    Attributes:
        tweet_data (str): Текст твита, 1-280 символов, разрешены буквы, цифры, пробелы и знаки препинания.
        tweet_media_ids (List[int]): Список ID загруженных медиафайлов, максимум 10 положительных чисел.
    """

    tweet_data: str = Field(
        ...,
        min_length=1,  # твит не может быть пустым
        max_length=280,
        pattern=r"^[\w\s\-'.?!,:;а-яА-ЯёЁ]*$",  # твит может содержать такие символы.
        description="Текст твита",
        json_schema_extra={"example": "Привет, это мой твит!"},
    )
    tweet_media_ids: conlist(conint(gt=0), max_length=10) = Field(  # type: ignore[valid-type]
        default_factory=list,
        description="ID загруженных медиа файлов",
        json_schema_extra={"example": [1, 2]},
    )  # id только положительные числа, разрешенно максимум 10 id медиафайлов.


class TweetPostResponse(BaseSchema):
    """
    Схема ответа после успешного создания твита.

    Attributes:
        result (bool): Результат операции (True, если успешно).
        tweet_id (int): Уникальный ID созданного твита.
    """

    result: bool = Field(
        True, description="Результат", json_schema_extra={"example": True}
    )
    tweet_id: int = Field(
        gt=0, le=999999, description="ID твита", json_schema_extra={"example": 123}
    )


# ---------------- DELETE твита ----------------


class TweetDeleteSuccessResponse(BaseSchema):
    """Схема успешного удаления твита."""

    result: bool = Field(
        True, description="Результат", json_schema_extra={"example": True}
    )


# ---------------- GET твитов ----------------
class AuthorSchema(BaseSchema):
    """Схема автора твита."""

    id: int = Field(
        gt=0, le=999999, description="ID автора", json_schema_extra={"example": 1}
    )
    name: str = Field(
        min_length=2,
        max_length=30,
        pattern=r"^[a-zA-Zа-яА-ЯёЁ\s\-'.]+$",
        description="Имя автора",
        json_schema_extra={"example": "Альфонсо"},
    )


class LikeResponse(BaseSchema):
    """Схема лайка твита."""

    user_id: int = Field(
        gt=0, le=999999, description="ID пользователя", json_schema_extra={"example": 2}
    )
    name: str = Field(
        min_length=2,
        max_length=30,
        pattern=r"^[a-zA-Zа-яА-ЯёЁ\s\-'.]+$",
        description="Имя пользователя",
        json_schema_extra={"example": "Борис"},
    )


class TweetResponse(BaseSchema):
    """
    Схема твита в ответе API.

    Attributes:
        id (int): ID твита.
        content (str): Текст твита.
        attachments (List[str]): Ссылки на медиафайлы, максимум 10.
        author (AuthorSchema): Автор твита.
        likes (List[LikeResponse]): Список лайков.
    """

    id: int = Field(
        gt=0, le=999999, description="ID твита", json_schema_extra={"example": 123}
    )
    content: str = Field(
        min_length=1,
        max_length=280,
        pattern=r"^[\w\s\-'.?!,:;а-яА-ЯёЁ]*$",
        description="Текст твита",
        json_schema_extra={"example": "Привет, мир!"},
    )
    attachments: List[str] = Field(
        default_factory=list,
        description="Ссылки на медиа файлы",
        max_length=10,
    )
    author: AuthorSchema = Field(
        ...,
        description="Автор твита",
        json_schema_extra={"example": {"id": 1, "name": "Альфонсо"}},
    )
    likes: List[LikeResponse] = Field(
        default_factory=list,
        description="Лайки",
        json_schema_extra={
            "example": [{"user_id": 2, "name": "Борис"}, {"user_id": 3, "name": "Анна"}]
        },
    )


class TweetGetSuccessResponse(BaseSchema):
    """
    Схема ответа для запроса списка твитов пользователя.

    Attributes:
        result (bool): Результат операции (True, если успешно),
        tweets (List[TweetResponse]): Список твитов пользователя.
    """

    result: bool = Field(
        True, description="Результат", json_schema_extra={"example": True}
    )
    tweets: List[TweetResponse] = Field(
        default_factory=list,
        description="Список твитов пользователя",
        json_schema_extra={
            "example": [
                {
                    "id": 123,
                    "content": "Привет, мир!",
                    "attachments": [
                        "https://site.com/img1.png",
                        "https://site.com/img2.png",
                    ],
                    "author": {"id": 1, "name": "Альфонсо"},
                    "likes": [
                        {"user_id": 2, "name": "Борис"},
                        {"user_id": 3, "name": "Анна"},
                    ],
                },
                {
                    "id": 124,
                    "content": "Ещё один твит",
                    "attachments": [],
                    "author": {"id": 1, "name": "Альфонсо"},
                    "likes": [],
                },
            ]
        },
    )


# ---------------- Ошибка ----------------
class ErrorResponse(BaseSchema):
    """Схема ошибки."""

    result: bool = Field(
        False, description="Результат", json_schema_extra={"example": False}
    )
    error_type: str = Field(
        max_length=50,
        description="Тип ошибки",
        json_schema_extra={"example": "ValidationError"},
    )
    error_message: str = Field(
        max_length=200,
        description="Сообщение об ошибке",
        json_schema_extra={"example": "Tweet text cannot be empty"},
    )


# ---------------- Лайки ----------------
class LikePostSuccessResponse(BaseSchema):
    """Схема успешного создания лайка."""

    result: bool = Field(
        True, description="Результат", json_schema_extra={"example": True}
    )


class LikeDeleteSuccessResponse(BaseSchema):
    """Схема успешного удаления лайка."""

    result: bool = Field(
        True, description="Результат", json_schema_extra={"example": True}
    )


# ---------------- Медиа ----------------
class MediaPostSuccessResponse(BaseSchema):
    """Схема успешной загрузки медиафайла."""

    result: bool = Field(
        True, description="Результат", json_schema_extra={"example": True}
    )
    media_id: int = Field(
        gt=0,
        le=999999,
        description="ID медиа файла",
        json_schema_extra={"example": 222},
    )
