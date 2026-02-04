from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.db.base import Base
from src.models.associations import tweet_media

if TYPE_CHECKING:  # pragma: no cover
    from src.models.tweet import TweetModel  # для аннотаций


# =============================
# Модель Медиа.
# =============================


class MediaModel(Base):
    """
    Модель медиафайла. Таблица media.

    Атрибуты:
        id (int): Уникальный идентификатор медиафайла.
        file_path (str): Путь к файлу на сервере или URL.
        uploaded_at (datetime): Дата и время загрузки файла.
                                Устанавливается автоматически при добавлении.
        uploader_id (int): ID пользователя, который загрузил медиафайл.
        tweets (list[TweetModel]): Список твитов, к которым прикреплен данный медиафайл.
    """

    __tablename__ = "media"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False,
    )

    uploader_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )

    tweets: Mapped[list["TweetModel"]] = relationship(
        secondary=tweet_media, back_populates="media", lazy="selectin"
    )
