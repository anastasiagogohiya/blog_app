from sqlalchemy.orm import DeclarativeBase

# =============================
# Базовый класс для всех моделей SQLAlchemy
# =============================


class Base(DeclarativeBase):
    def __repr__(self) -> str:
        # Берём только колонки с реальными значениями
        filled = {
            c.name: getattr(self, c.name)
            for c in self.__table__.columns
            if getattr(self, c.name) is not None
        }

        if not filled:
            return f"<{self.__class__.__name__} (uninitialized)>"

        columns_str = ", ".join(f"{k}={v!r}" for k, v in filled.items())
        return f"<{self.__class__.__name__}({columns_str})>"
