from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.base import Base
from src.models.associations import followers_table, likes

if TYPE_CHECKING:  # pragma: no cover
    from src.models.tweet import TweetModel


# =============================
# Модель Пользователя.
# =============================


class UserModel(Base):
    """
    Модель пользователя. Таблица users.

    Атрибуты:
        id (int): Уникальный идентификатор пользователя.
        name (str): Имя пользователя.
        api_key (str): Уникальный ключ API для пользователя.
        tweets (list[TweetModel]): Список твитов, созданных пользователем.
        liked_tweets (list[TweetModel]): Список твитов, которые пользователь лайкнул.
        followers (list[UserModel]): Список пользователей, которые подписаны на этого пользователя.
        following (list[UserModel]): Список пользователей, на которых подписан этот пользователь.
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # быстрый поиск по имени
    api_key: Mapped[str] = mapped_column(
        String(40), unique=True, nullable=False, index=True
    )  # быстрый поиск по api_key

    # -----------Связи-------------------------

    # Связь с твитами. Не используем каскадное удаление, чтобы твиты оставались
    # даже если пользователь будет удалён.
    tweets: Mapped[list["TweetModel"]] = relationship(
        back_populates="author", lazy="selectin"
    )

    liked_tweets: Mapped[list["TweetModel"]] = relationship(
        secondary=likes, back_populates="liked_by", lazy="selectin"
    )

    followers: Mapped[list["UserModel"]] = relationship(
        secondary=followers_table,
        primaryjoin=id == followers_table.c.following_id,
        secondaryjoin=id == followers_table.c.follower_id,
        backref="following",
        lazy="selectin",
    )

    if TYPE_CHECKING:
        following: Mapped[list["UserModel"]]  # Мypy будет считать тип корректным
