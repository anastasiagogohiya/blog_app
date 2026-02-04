from src.db.session import get_session
from src.models.user import UserModel

# =============================
# Заливка тестовых пользователей в БД
# =============================


async def seed_users():
    async for session in get_session():  # используем асинхронный генератор get_session
        users = [
            UserModel(name="Test", api_key="test"),
            UserModel(name="Brad", api_key="k101"),
            UserModel(name="Jennifer", api_key="k102"),
            UserModel(name="Ilon", api_key="k103"),
        ]
        session.add_all(users)
        await session.commit()
        break  # обязательно, чтобы выйти из генератора после одного yield


if __name__ == "__main__":
    import asyncio

    asyncio.run(seed_users())
