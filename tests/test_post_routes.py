import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.models.tweet import TweetModel

# ========================
# Тесты создания твита
# ========================


# ========================
# Хелпер для проверки структуры твита
# ========================
def assert_tweet_schema(tweet):
    assert "id" in tweet and isinstance(tweet["id"], int)
    assert "content" in tweet and isinstance(tweet["content"], str)
    assert "attachments" in tweet and isinstance(tweet["attachments"], list)
    for attachment in tweet["attachments"]:
        assert isinstance(attachment, str)
    assert "author" in tweet and isinstance(tweet["author"], dict)
    assert "id" in tweet["author"] and isinstance(tweet["author"]["id"], int)
    assert "name" in tweet["author"] and isinstance(tweet["author"]["name"], str)
    assert "likes" in tweet and isinstance(tweet["likes"], list)
    for like in tweet["likes"]:
        assert "user_id" in like and isinstance(like["user_id"], int)
        assert "name" in like and isinstance(like["name"], str)


# ========================
# Тесты создания твита без медиа (успешные)
# ========================


@pytest.mark.asyncio
async def test_create_tweet_text_only(authorized_client_first, post_tweet_factory):
    """
    Сценарий: авторизованный пользователь создаёт твит с текстом, без медиа.
    Входные данные: tweet_data="Все будет хорошо!", tweet_media_ids=[]
    Ожидаемый результат: статус 201, result=True, tweet_id присутствует
    """
    response = await post_tweet_factory(authorized_client_first, "Все будет хорошо!")
    assert response.status_code == 201
    data = response.json()
    assert data["result"] is True
    assert isinstance(data["tweet_id"], int)


# ========================
# Тесты валидации контента твита (ошибки)
# ========================


@pytest.mark.asyncio
@pytest.mark.parametrize("tweet_content", ["", "   ", "oho" * 300])
async def test_create_tweet_invalid_content(
    authorized_client_first, tweet_content, post_tweet_factory
):
    """
    Сценарий: авторизованный пользователь отправляет
    - пустой твит,
    - твит только с пробелами,
    - слишком длинный твит.
    Входные данные: tweet_data=tweet_content, tweet_media_ids=[]
    Ожидаемый результат: статус 422 (validation error)
    """
    response = await post_tweet_factory(authorized_client_first, tweet_content)
    assert response.status_code == 422


# ========================
# Тесты авторизации
# ========================


@pytest.mark.asyncio
async def test_create_tweet_no_api_key(client, post_tweet_factory):
    """
    Сценарий: клиент без API key пытается создать твит.
    Входные данные: tweet_data="Все будет хорошо!", tweet_media_ids=[]
    Ожидаемый результат: статус 422 (FastAPI validation, ключ не передан)
    """
    response = await post_tweet_factory(client, "Все будет хорошо!")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_tweet_wrong_api_key(client, post_tweet_factory):
    """
    Сценарий: клиент с неправильным API key пытается создать твит.
    Входные данные: headers={"api-key": "99999"}, tweet_data="Все будет хорошо!", tweet_media_ids=[]
    Ожидаемый результат: статус 401, result=False, error_type="HTTPException", error_message="Wrong API key"
    """
    header = {"api-key": "99999"}
    response = await post_tweet_factory(client, "Все будет хорошо!", headers=header)

    assert response.status_code == 401
    data = response.json()
    assert data["result"] is False
    assert data["error_type"] == "HTTPException"
    assert data["error_message"] == "Wrong API key"


# ========================
# Тесты с медиа
# ========================


@pytest.mark.asyncio
async def test_create_tweet_with_valid_media(
    authorized_client_first, post_tweet_factory, media_for_user
):
    """
    Сценарий: авторизованный пользователь создаёт твит с существующими медиа.
    Входные данные: tweet_data="Все будет хорошо!", tweet_media_ids=[1,2]
    Ожидаемый результат: статус 201, result=True, tweet_id присутствует
    """
    media_ids = [m.id for m in media_for_user]
    response = await post_tweet_factory(
        authorized_client_first, "Все будет хорошо!", media_ids
    )

    data = response.json()
    assert response.status_code == 201
    assert data["result"] is True
    assert "tweet_id" in data
    assert isinstance(data["tweet_id"], int)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "tweet_media_ids",
    [[100], [1, 666], ["1", 666], [2]],
    ids=["nonexistent", "partial_invalid", "wrong_format", "foreign_media"],
)
async def test_create_tweet_with_invalid_media(
    authorized_client_first, post_tweet_factory, tweet_media_ids
):
    """
    Сценарий: авторизованный пользователь пытается создать твит с несуществующими медиа:
    - нет медиа под id 100
    - в списке медиа нет медиа с id 666
    - в списке медиа id должен быть формат цифр
    - не медиа id данного пользователя (существующее, но другого пользователя) id 2 заливал другой пользователь.
    Входные данные: tweet_data="Привет из космоса!", tweet_media_ids=[100]
    Ожидаемый результат: статус 400, result=False, error_message="Invalid media ids"
    """

    response = await post_tweet_factory(
        authorized_client_first, "Привет из космоса!", tweet_media_ids
    )
    assert response.status_code == 400
    data = response.json()
    assert data["result"] is False
    assert data["error_message"] == "Invalid media ids"


@pytest.mark.asyncio
async def test_create_tweet_with_mixed_media(
    authorized_client_first, post_tweet_factory, media_for_user
):
    """
    Сценарий: авторизованный пользователь отправляет
    твит с частью существующих медиа и частью несуществующих.
    Входные данные: tweet_data="Тест твита", tweet_media_ids=[valid_id, 999]
    Ожидаемый результат: статус 400, result=False, error_message="Invalid media ids"
    """
    valid_id = media_for_user[0].id
    media_ids = [valid_id, 999]

    response = await post_tweet_factory(
        authorized_client_first, "Привет из космоса!", media_ids
    )
    assert response.status_code == 400
    data = response.json()
    assert data["result"] is False
    assert data["error_message"] == "Invalid media ids"


@pytest.mark.asyncio
async def test_tweet_rollback_on_media_error(
    authorized_client_first, media_for_user, async_session
):
    """
    Сценарий: твит с одной валидной и одной невалидной медиа не должен сохраняться.
    Входные данные: tweet_data="Текста твита для отката", tweet_media_ids=[валидный, невалидный]
    Ожидаемый результат: статус 400, твит не создаётся в БД
    """
    valid_id = media_for_user[0].id
    invalid_id = 666  # несуществующий медиа ID

    # Попытка создать твит через эндпоинт
    response = await authorized_client_first.post(
        "/api/tweets",
        json={"tweet_data": "Тест rollback", "tweet_media_ids": [valid_id, invalid_id]},
    )

    assert response.status_code == 400
    data = response.json()
    assert data["result"] is False
    assert data["error_message"] == "Invalid media ids"


# ========================
# Тесты вывода ленты твитов (успешный ответ)
# ========================


@pytest.mark.asyncio
async def test_get_tweets_list(authorized_client_first, get_tweet_factory):
    """Авторизованный пользователь получает ленту твитов"""
    response = await get_tweet_factory(authorized_client_first)
    assert response.status_code == 200
    data = response.json()
    assert "tweets" in data and isinstance(data["tweets"], list)
    for tweet in data["tweets"]:
        assert_tweet_schema(tweet)


# ========================
# Пустая лента
# ========================
@pytest.mark.asyncio
async def test_get_tweets_empty_feed(authorized_client_third, get_tweet_factory):
    """Если пользователь не подписан ни на кого (id 3), лента пуста"""
    response = await get_tweet_factory(authorized_client_third)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data["tweets"], list)
    assert len(data["tweets"]) == 0


# ========================
# Авторизация
# ========================
@pytest.mark.asyncio
async def test_get_tweets_unauthorized(client, get_tweet_factory):
    """Неавторизованный пользователь получает 401"""
    response = await get_tweet_factory(client)
    assert response.status_code == 422


# ========================
# Тесты по удалению твита (успешный вариант)
# ========================


@pytest.mark.asyncio
async def test_tweet_cancellation(authorized_client_first, async_session, engine):
    """Пользователь спешно удаляет свой твит.
    return result: True"""
    tweet_id = 1  # 1st user's tweet has id 1
    response = await authorized_client_first.delete(f"/api/tweets/{tweet_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["result"] is True

    # проверка что действительно удалили
    async_session_maker = async_sessionmaker(
        bind=engine,
        expire_on_commit=False,
    )

    async with async_session_maker() as session:
        result = await session.execute(
            select(TweetModel).where(TweetModel.id == tweet_id)
        )
        tweet = result.scalar_one_or_none()

    assert tweet is None

    # ========================
    # Тесты по удалению твита (неудачный вариант)
    # ========================


@pytest.mark.asyncio
@pytest.mark.parametrize("tweet_id", [666, 2])
async def test_tweet_wrong_cancellation(authorized_client_first, tweet_id):
    """Пользователь неудачно удаляет твит:
    - удаляет несуществующий твит
    - удаляет чужой твит"""

    response = await authorized_client_first.delete(f"/api/tweets/{tweet_id}")
    assert response.status_code == 404
    data = response.json()
    assert data["result"] is False
    assert data["error_type"] == "HTTPException"
    assert data["error_message"] == "Tweet not found"


# ========================
# Тесты по созданию лайка твита (успешный вариант)
# ========================
@pytest.mark.asyncio
async def test_like_creation(authorized_client_first):
    """Тест на успешное создание лайка"""
    tweet_id = 2  # Brad like Jennifer's tweet id 2
    # User 1 likes user 2
    response = await authorized_client_first.post(f"/api/tweets/{tweet_id}/likes")
    assert response.status_code == 201
    data = response.json()
    assert data["result"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize("wrong_tweet_id", [" ", "id"])
async def test_like_creation_wrong_format_tweet(
    authorized_client_first, wrong_tweet_id
):
    """Тест на создание лайка:
    - пробел в твит id
    - id в виде str
    """

    response = await authorized_client_first.post(f"/api/tweets/{wrong_tweet_id}/likes")
    assert response.status_code == 422
    data = response.json()
    assert data["result"] is False
    assert data["error_type"] == "ValidationError"
    assert data["error_message"] == "Invalid request parameters"


@pytest.mark.asyncio
@pytest.mark.parametrize("wrong_tweet_id", [666])
async def test_like_creation_wrong_tweet(authorized_client_first, wrong_tweet_id):
    """Тест на создание лайка:
    - несуществующий id твит
    """

    response = await authorized_client_first.post(f"/api/tweets/{wrong_tweet_id}/likes")
    assert response.status_code == 404
    data = response.json()
    assert data["result"] is False
    assert data["error_type"] == "HTTPException"
    assert data["error_message"] == "Tweet not found"


@pytest.mark.asyncio
@pytest.mark.parametrize("wrong_tweet_id", [1])
async def test_like_creation_own_tweet(authorized_client_first, wrong_tweet_id):
    """Тест на создание лайка:
    - лайкает свой же твит
    """

    response = await authorized_client_first.post(f"/api/tweets/{wrong_tweet_id}/likes")
    assert response.status_code == 403
    data = response.json()
    assert data["result"] is False
    assert data["error_type"] == "HTTPException"
    assert data["error_message"] == "Cannot like own tweet"


@pytest.mark.asyncio
async def test_like_twice_and_delete(authorized_client_second):
    """Пользователь:
    - дважды лайкает один и тот же твит.
    - успешно удаляет лайк
    - повторно пытается удалить лайк."""

    tweet_id = 1
    # Первый лайк
    response = await authorized_client_second.post(f"/api/tweets/{tweet_id}/likes")
    assert response.status_code == 201

    # Второй лайк
    response = await authorized_client_second.post(f"/api/tweets/{tweet_id}/likes")
    assert response.status_code == 400
    data = response.json()
    assert data["result"] is False
    assert data["error_type"] == "HTTPException"
    assert data["error_message"] == "Like already exists"

    # Удаление лайка
    tweet_id = 1
    response = await authorized_client_second.delete(f"/api/tweets/{tweet_id}/likes")
    assert response.status_code == 200
    data = response.json()
    assert data["result"] is True

    # Проверка, что лайк удалён (повторное удаление должно падать)
    response = await authorized_client_second.delete(f"/api/tweets/{tweet_id}/likes")
    assert response.status_code == 404
    data = response.json()
    assert data["result"] is False
    assert data["error_message"] == "Like not found"
