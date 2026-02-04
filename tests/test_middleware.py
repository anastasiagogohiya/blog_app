import pytest
from httpx import AsyncClient

from src.core.config import settings

# ========================
# Тесты middleware
# ========================


@pytest.mark.asyncio
async def test_security_headers_present(client: AsyncClient):
    """
    Проверяем, что основные заголовки безопасности присутствуют
    в любом ответе API, даже при ошибках (401, 422).

    Проверяет:
    - X-Content-Type-Options: nosniff
    - X-Frame-Options: DENY
    - Strict-Transport-Security
    - Permissions-Policy
    """
    response = await client.get("/api/users/me")  #

    assert response.status_code in [401, 422]

    assert response.headers.get("x-content-type-options") == "nosniff"
    assert response.headers.get("x-frame-options") == "DENY"
    assert "strict-transport-security" in response.headers
    assert "permissions-policy" in response.headers


@pytest.mark.asyncio
async def test_csp_different_policies(client: AsyncClient):
    """
    Проверяем, что Content-Security-Policy (CSP) отличается для API и Swagger UI.

    - Для API: блокировка всех сторонних ресурсов (default-src 'self')
    - Для Swagger: разрешены CDN ресурсы (например, cdn.jsdelivr.net)
    """
    api_resp = await client.get("/api/users/me")
    csp_api = api_resp.headers.get("content-security-policy", "")
    assert "default-src 'self'" in csp_api

    # Swagger — CDN разрешен
    docs_resp = await client.get("/docs")
    csp_docs = docs_resp.headers.get("content-security-policy", "")
    assert "cdn.jsdelivr.net" in csp_docs


@pytest.mark.asyncio
async def test_cors_allowed_origins(client: AsyncClient):
    """
    Проверяем политику CORS.

    - Разрешенный Origin: должен присутствовать в access-control-allow-origin
    - Не разрешенный Origin: не должен быть разрешен
    """
    resp = await client.options(
        "/api/users/me", headers={"Origin": "http://localhost:3000"}
    )
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:3000"

    # НЕ разрешенный origin
    resp = await client.options(
        "/api/users/", headers={"Origin": "https://punishement.com"}
    )
    assert "https://punishment.com" not in resp.headers.get(
        "access-control-allow-origin", ""
    )


@pytest.mark.asyncio
async def test_malicious_headers_safe(authorized_client_first: AsyncClient):
    """
    Проверяем, что middleware API корректно обрабатывает потенциально
    вредоносные заголовки и не ломается на XSS/инъекциях.

    Заголовки включают:
    - X-Forwarded-For с некорректными значениями
    - Content-Type с необычными символами
    - User-Agent с XSS скриптами
    - Cookie с SQL инъекцией
    """
    malicious_headers = {
        "X-Forwarded-For": "127.0.0.1,1.1.1.1,smile.com",
        "Content-Type": "../malicious; charset=bomb",
        "User-Agent": "<script>alert('XSS')</script>",
        "Cookie": "session='; DROP TABLE users;--",
    }

    resp = await authorized_client_first.get("/api/users/me", headers=malicious_headers)
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_swagger_ui_protected(client: AsyncClient):
    """
    Проверяем, что Swagger UI корректно загружается и использует ресурсы с CDN.
    """
    resp = await client.get("/docs")
    assert resp.status_code == 200
    assert "swagger" in resp.text.lower()
