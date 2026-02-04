import os
from io import BytesIO

from dotenv import load_dotenv

# -----------------------------
# Конфиг для тестовой базы
# -----------------------------
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"
load_dotenv()  # Загружаем .env для pytest иначе падает тест проверки get_session()
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from src.core.config import settings
from src.db.base import Base
from src.db.session import get_session
from src.main import create_app
from src.models import MediaModel
from src.models.tweet import TweetModel
from src.models.user import UserModel

# -----------------------------
# Отключаем rate limiting для тестов (иначе тесты падают)
# -----------------------------


@pytest.fixture(scope="session", autouse=True)
def disable_rate_limiting():
    """Отключает rate limiting для ВСЕХ тестов через env."""
    os.environ["RATE_LIMIT_ENABLED"] = "false"
    yield
    os.environ["RATE_LIMIT_ENABLED"] = "true"  # Восстановление


# -----------------------------
# Движок и таблицы
# -----------------------------
@pytest_asyncio.fixture(scope="session")
async def engine():
    """Фикстура движка и создания таблиц в БД."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


# -----------------------------
# Асинхронная сессия с rollback
# -----------------------------
@pytest_asyncio.fixture(scope="function")
async def async_session(engine):
    maker = async_sessionmaker(bind=engine, expire_on_commit=False)
    async with maker() as session:
        # транзакция ДО HTTP запросов
        await session.begin()
        yield session
        # Автоматический rollback всех изменений после теста
        await session.rollback()


# -----------------------------
# Приложение с переопределением сессии
# -----------------------------
@pytest_asyncio.fixture(scope="function")
async def app(async_session):
    app = create_app()

    def get_test_session():  # Синхронная функция БЕЗ yield
        return async_session

    app.dependency_overrides[get_session] = get_test_session
    yield app


# -----------------------------
# Клиент
# -----------------------------
@pytest_asyncio.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client


# -----------------------------
# Авторизованные клиенты
# -----------------------------


@pytest_asyncio.fixture
async def authorized_client_first(client, test_users):
    client.headers.update({"api-key": test_users["user1"].api_key})
    yield client


@pytest_asyncio.fixture
async def authorized_client_second(client, test_users):
    client.headers.update({"api-key": test_users["user2"].api_key})
    yield client


@pytest_asyncio.fixture
async def authorized_client_third(client, test_users):
    client.headers.update({"api-key": test_users["user3"].api_key})
    yield client


# -----------------------------
# Тестовые пользователи и твиты
# -----------------------------
@pytest_asyncio.fixture
async def test_users(async_session):
    # очищаем таблицы
    for table in ["tweet_media", "tweets", "media", "users"]:
        await async_session.execute(text(f"DELETE FROM {table}"))

    users = [
        UserModel(name="Brad", api_key="k101"),
        UserModel(name="Jennifer", api_key="k102"),
        UserModel(name="Leonardo", api_key="k103"),
        UserModel(name="Ilon", api_key="k104"),
    ]
    async_session.add_all(users)
    await async_session.flush()  # получаем id пользователей

    tweets = [
        TweetModel(
            content="Да, я один из людей, которых вы ненавидите за выигрыш в генетической лотерее.",
            author_id=users[0].id,
        ),
        TweetModel(
            content="Нужно меньше думать, больше жить.",
            author_id=users[1].id,
        ),
    ]
    async_session.add_all(tweets)
    await async_session.commit()

    yield {
        "user1": users[0],
        "user2": users[1],
        "user3": users[2],
        "user4": users[3],
        "session": async_session,
    }


# -----------------------------
# Медиа
# -----------------------------
@pytest_asyncio.fixture
async def media_for_user(test_users, async_session):
    user1 = test_users["user1"]
    await async_session.execute(text("DELETE FROM media"))

    media = [
        MediaModel(file_path="pic1.png", uploader_id=user1.id),
        MediaModel(file_path="pic2.png", uploader_id=user1.id),
    ]
    async_session.add_all(media)
    await async_session.flush()

    yield media


@pytest.fixture(autouse=True, scope="function")
def mock_upload_dir(tmp_path, monkeypatch):
    """Автоматически патчит upload_dir для ВСЕХ тестов в файле"""
    import src.services.media_service as media_service

    monkeypatch.setattr(media_service.settings, "upload_dir", str(tmp_path))
    yield tmp_path


@pytest_asyncio.fixture
async def created_media(authorized_client_first):
    # monkeypatch уже применён глобально
    fake_file = BytesIO(b"test data")
    post_response = await authorized_client_first.post(
        "/api/medias", files={"file": ("test.jpg", fake_file, "image/jpeg")}
    )
    post_response.raise_for_status()
    return post_response.json()["media_id"]


# -----------------------------
# Фабрики для твитов
# -----------------------------


@pytest_asyncio.fixture
async def post_tweet_factory():
    async def create(client, tweet_text, media_ids=None, headers=None):
        if media_ids is None:
            media_ids = []
        if headers is None:
            headers = {}
        response = await client.post(
            "/api/tweets",
            json={"tweet_data": tweet_text, "tweet_media_ids": media_ids},
            headers=headers,
        )
        return response

    return create


@pytest_asyncio.fixture
async def get_tweet_factory():
    async def get_tweets(client, headers=None):
        if headers is None:
            headers = {}
        response = await client.get("/api/tweets", headers=headers)
        return response

    return get_tweets


@pytest_asyncio.fixture
async def delete_tweet_factory():
    async def delete_tweet(client, tweet_id, headers=None):
        if headers is None:
            headers = {}
        response = await client.delete(f"/api/tweets/{tweet_id}", headers=headers)
        return response

    return delete_tweet
