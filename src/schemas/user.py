from typing import Any, List

from pydantic import BaseModel, ConfigDict, Field, field_validator

# =============================
# Схемы Пользователей.
# =============================


class BaseSchema(BaseModel):
    """
    Базовая схема для сериализации ORM в JSON.

    Автоматически обрабатывает:
    - запрет неизвестных полей (extra='forbid')
    - очистку всех строковых полей от лишних пробелов
    """

    model_config = ConfigDict(
        from_attributes=True, extra="forbid"  # Запрещаем неизвестные поля!
    )

    @field_validator("*", mode="before")
    @classmethod
    def strip_strings(cls, v: Any) -> Any:
        """Автоматическая очистка всех строк от лишних пробелов"""
        if isinstance(v, str):
            return v.strip()
        return v


# ---------------- FOLLOW ----------------
class FollowUserSuccessResponse(BaseSchema):
    """Ответ при успешной подписке на пользователя"""

    result: bool = Field(
        True, description="Результат", json_schema_extra={"example": True}
    )


class FollowDeleteSuccessResponse(BaseSchema):
    """Ответ при успешном удалении подписки"""

    result: bool = Field(
        True, description="Результат", json_schema_extra={"example": True}
    )


class FollowSchema(BaseSchema):
    """Схема пользователя в списке подписчиков или подписок"""

    id: int = Field(
        gt=0, le=999999, description="ID пользователя", json_schema_extra={"example": 2}
    )
    name: str = Field(
        min_length=2,
        max_length=30,
        pattern=r"^[a-zA-Zа-яА-ЯёЁ\s\-'.]+$",
        description="Имя пользователя",
        json_schema_extra={"example": "Альфонсо"},
    )


# ---------------- USER ----------------
class UserSchema(BaseSchema):
    """Схема полного пользователя с подписчиками и подписками"""

    id: int = Field(
        gt=0, le=999999, description="ID пользователя", json_schema_extra={"example": 1}
    )
    name: str = Field(
        min_length=2,
        max_length=30,
        pattern=r"^[a-zA-Zа-яА-ЯёЁ\s\-'.]+$",
        description="Имя пользователя",
        json_schema_extra={"example": "Альфонсо"},
    )
    followers: List[FollowSchema] = Field(
        default_factory=list,
        max_length=1000,
        description="Пользователи, которые подписаны на этого пользователя",
        json_schema_extra={
            "examples": [{"id": 2, "name": "Борис"}, {"id": 3, "name": "Виктор"}]
        },
    )
    following: List[FollowSchema] = Field(
        default_factory=list,
        max_length=1000,
        description="Пользователи, на которых подписан этот пользователь",
        json_schema_extra={
            "examples": [{"id": 4, "name": "Галина"}, {"id": 5, "name": "Дмитрий"}]
        },
    )


class UserProfileSuccessResponse(BaseSchema):
    """Ответ с информацией о профиле пользователя"""

    result: bool = Field(
        True, description="Результат", json_schema_extra={"example": True}
    )
    user: UserSchema = Field(
        ...,
        description="Информация из профиля пользователя",
        json_schema_extra={
            "id": 1,
            "name": "Альфонсо",
            "followers": [{"id": 2, "name": "Борис"}, {"id": 3, "name": "Виктор"}],
            "following": [{"id": 4, "name": "Галина"}, {"id": 5, "name": "Дмитрий"}],
        },
    )
