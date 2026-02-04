import pytest

# ========================
# Тесты роутов работы с пользователями
# ========================


# -----------------------------
# GET /api/users/me
# -----------------------------
@pytest.mark.asyncio
async def test_get_my_profile(authorized_client_first, test_users):
    """
    Проверяем получение профиля текущего авторизованного пользователя.

    Проверяет:
    - Статус 200 при корректном API key
    - Поля пользователя: id, name
    - Поля followers и following — списки
    """
    client = authorized_client_first
    user1 = test_users["user1"]

    response = await client.get("/api/users/me")
    assert response.status_code == 200

    data = response.json()
    assert data["result"] is True
    assert data["user"]["id"] == user1.id
    assert data["user"]["name"] == user1.name
    assert isinstance(data["user"]["followers"], list)
    assert isinstance(data["user"]["following"], list)


@pytest.mark.asyncio
async def test_get_my_profile_wrong_api_key(client):
    """
    Проверяем поведение при неверном API key.

    Ожидаем:
    - Статус 401
    - result=False
    - error_type и error_message соответствуют ошибке авторизации
    """
    response = await client.get("/api/users/me", headers={"api-key": "wrong-key"})
    assert response.status_code == 401
    data = response.json()
    assert data["result"] is False
    assert data["error_type"] == "HTTPException"
    assert data["error_message"] == "Wrong API key"


# -----------------------------
# GET /api/users/{id}
# -----------------------------
@pytest.mark.asyncio
@pytest.mark.parametrize(
    "user_id, expected_status",
    [
        (666, 404),  # несуществующий ID
        ("oho", 422),  # неправильный формат
        (2, 200),  # существующий ID
    ],
)
async def test_get_another_user_profile(
    authorized_client_first, user_id, expected_status
):
    """
    Проверяет получение профиля другого пользователя по ID.

    Проверяет:
    - 200 для существующего пользователя с корректными данными
    - 404 для несуществующего пользователя
    - 422 для некорректного формата ID
    """
    response = await authorized_client_first.get(f"/api/users/{user_id}")
    assert response.status_code == expected_status

    data = response.json()

    if expected_status == 200:
        assert data["result"] is True
        assert data["user"]["id"] == 2
        assert data["user"]["name"] == "Jennifer"
        assert isinstance(data["user"]["followers"], list)
        assert isinstance(data["user"]["following"], list)

    elif expected_status == 404:
        assert data["result"] is False
        assert data["error_type"] == "HTTPException"
        assert data["error_message"] == "No such user"

    elif expected_status == 422:
        assert data["result"] is False
        assert data["error_type"] == "ValidationError"
        assert data["error_message"] == "Invalid request parameters"


# -----------------------------
# POST /api/users/{id}/follow
# -----------------------------
@pytest.mark.asyncio
async def test_follow_user(authorized_client_first, test_users):
    """
    Проверяет подписку текущего пользователя на другого пользователя.

    Проверяет:
    - Успешную подписку на другого пользователя
    - Ошибку при повторной подписке на того же пользователя
    - Ошибку при попытке подписаться на самого себя
    """
    user1 = test_users["user1"]  # Brad
    user2 = test_users["user2"]  # Jennifer

    # Подписка на другого пользователя — успех
    response = await authorized_client_first.post(f"/api/users/{user2.id}/follow")
    assert response.status_code == 200
    data = response.json()
    assert data["result"] is True

    # Подписка повторно — ошибка
    response = await authorized_client_first.post(f"/api/users/{user2.id}/follow")
    assert response.status_code == 400
    data = response.json()
    assert data["result"] is False
    assert data["error_type"] == "HTTPException"
    assert data["error_message"] == "User already follows this user"

    # Попытка подписаться на себя — ошибка
    response = await authorized_client_first.post(f"/api/users/{user1.id}/follow")
    assert response.status_code == 400
    data = response.json()
    assert data["result"] is False
    assert data["error_type"] == "HTTPException"
    assert data["error_message"] == "You cannot follow yourself"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "user_id, expected_status, expected_error",
    [
        (9999, 404, "User not found"),  # несуществующий ID
        ("abc", 422, "Invalid request parameters"),  # неправильный формат
        (2, 200, None),  # существующий ID (но не self, чтобы не конфликтовать)
    ],
)
async def test_follow_nonexistent_user(
    authorized_client_third, user_id, expected_status, expected_error
):
    """
    Проверяет POST /api/users/{id}/follow для:
    - несуществующих пользователей
    - некорректных параметров
    - существующих пользователей (успешная подписка)
    """
    response = await authorized_client_third.post(f"/api/users/{user_id}/follow")
    assert response.status_code == expected_status

    data = response.json()
    if expected_status == 200:
        assert data["result"] is True
    else:
        assert data["result"] is False
        assert (
            data["error_type"] == "HTTPException"
            if expected_status == 404
            else "ValidationError"
        )
        assert data["error_message"] == expected_error


# -----------------------------
# DELETE /api/users/{id}/follow
# -----------------------------
@pytest.mark.asyncio
async def test_unfollow_user(authorized_client_first):
    """
    Проверяет удаление подписки на пользователя.

    Проверяет:
    - Успешное удаление существующей подписки
    - Ошибку при повторном удалении подписки
    - Ошибку при попытке удалить подписку на несуществующего пользователя
    """
    user = 3

    # Сначала первый авториз пользователь BRad подписывается на пользователя Jennifer
    response = await authorized_client_first.post(f"/api/users/{user}/follow")
    assert response.status_code == 200

    # Удаляем подписку — успех
    response = await authorized_client_first.delete(f"/api/users/{user}/follow")
    assert response.status_code == 200
    data = response.json()
    assert data["result"] is True

    # Повторное удаление подписки — ошибка
    response = await authorized_client_first.delete(f"/api/users/{user}/follow")
    assert response.status_code == 404
    data = response.json()
    assert data["result"] is False
    assert data["error_type"] == "HTTPException"
    assert data["error_message"] == "User not follows this user"

    # Попытка удалить подписку на несуществующего пользователя
    response = await authorized_client_first.delete(f"/api/users/9999/follow")
    assert response.status_code == 404
    data = response.json()
    assert data["result"] is False
    assert data["error_type"] == "HTTPException"
    assert data["error_message"] == "User not found"
