from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.base import Base
from src.models.associations import likes, tweet_media

if TYPE_CHECKING:  # pragma: no cover
    from src.models.media import MediaModel
    from src.models.user import UserModel


# =============================
# Модель Твита.
# =============================


class TweetModel(Base):
    """
    Модель твита. Таблица tweets.

    Атрибуты:
        id (int): Уникальный идентификатор твита.
        content (str): Содержимое твита.
        created_at (datetime): Дата и время создания твита.
                               Заполняется автоматически сервером при создании.
        author_id (int): ID пользователя, который создал твит.
        author (UserModel): Ссылка на объект пользователя (автора твита).
        likes_count (int): Общее кол-во лайков на id твита. По умолчанию 0.
        media (list[MediaModel]): Список медиафайлов, прикрепленных к твиту.
        liked_by (list[UserModel]): Список пользователей, которые лайкнули твит.
    """

    __tablename__ = "tweets"

    id: Mapped[int] = mapped_column(primary_key=True)
    content: Mapped[str] = mapped_column(String(280), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    likes_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, index=True  # для сортировки по популярности
    )  # Поле для отображения в фронтэнде. Общее кол-во лайков на id твита. По умолчанию 0.

    # -----------Связи-------------------------

    author: Mapped["UserModel"] = relationship(back_populates="tweets", lazy="selectin")

    # Список медиа которые прикреплены к твиту
    media: Mapped[list["MediaModel"]] = relationship(
        "MediaModel",
        secondary=tweet_media,  # через таблицу tweet_media
        back_populates="tweets",
        lazy="selectin",
    )

    # Список пользователей, которые лайкнули твит
    liked_by: Mapped[list["UserModel"]] = relationship(
        "UserModel",  # связь с UserModel
        secondary=likes,  # через таблицу likes
        back_populates="liked_tweets",
        lazy="selectin",
    )
