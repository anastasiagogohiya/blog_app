from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Table,
    UniqueConstraint,
    func,
)

from src.db.base import Base

# =============================
# Промежуточные таблицы (association tables) для связей многие-ко-многим.
# Отношения между пользователями, твитами и медиа.
# =============================


# Таблица связи между твитами и медиафайлами
tweet_media = Table(
    "tweet_media",
    Base.metadata,
    Column("tweet_id", ForeignKey("tweets.id", ondelete="CASCADE"), primary_key=True),
    Column("media_id", ForeignKey("media.id"), primary_key=True),
)  # при удалении твита пользователем, из этой таблицы удаляется строчка.

# Таблица лайков: id пользователя, id твита и дата создания лайка.
likes = Table(
    "likes",
    Base.metadata,
    Column("user_id", ForeignKey("users.id"), primary_key=True),  # кто лайкнул
    Column(
        "tweet_id", ForeignKey("tweets.id"), primary_key=True
    ),  # какой твит лайкнули
    Column(
        "created_at",  # время создания лайка
        DateTime,
        server_default=func.now(),
        nullable=False,
    ),
)

# Таблица подписок между пользователями
followers_table = Table(
    "followers",
    Base.metadata,
    Column("follower_id", ForeignKey("users.id"), primary_key=True),  # кто подписан
    Column(
        "following_id", ForeignKey("users.id"), primary_key=True
    ),  # на кого подписан
    Column(
        "created_at",  # время создания подписки
        DateTime,
        server_default=func.now(),
        nullable=False,
    ),
    UniqueConstraint(
        "follower_id",
        "following_id",
        name="uq_follow",  # уникальное сочетание подписчик-подписка
    ),
)
