import pytest
from sqlalchemy import select, text

from src.db.session import get_session, get_session_factory
from src.models.user import UserModel

# ========================
# Тесты работы фабрики сессий и базовой модели БД (commit и rollback асинхронного генератора тестируется через роуты)
# ========================


@pytest.mark.asyncio
async def test_get_session_factory(async_session):
    """
    Проверяем работу фабрики сессий get_session_factory.

    - Проверяем, что возвращается объект async_sessionmaker
    - Проверяем, что можно создавать сессии (AsyncSession)
    - Проверяем, что сессия может выполнять простой SQL-запрос
    """
    # Получаем фабрику
    factory = get_session_factory()

    # Проверяем, что это async_sessionmaker
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

    assert isinstance(factory, async_sessionmaker)

    # Проверяем, что можно создать сессию и делать запрос
    async with factory() as session:
        result = await session.execute(text("SELECT 1"))
        assert result.scalar_one() == 1


@pytest.mark.asyncio
async def test_base_repr_method(engine):
    """
    Тест метода __repr__ базовой модели UserModel (наследуется от Base).

    Проверяем:
    - Пустой объект → "<UserModel (uninitialized)>"
    - После заполнения части колонок → только заполненные поля отображаются
    - После заполнения всех полей → все поля отображаются в repr
    """
    users_table = UserModel()  # Пустая таблица
    assert repr(users_table) == "<UserModel (uninitialized)>"
    users_table.name = "Brad"  # заполнена только одна колонка
    assert repr(users_table) == "<UserModel(name='Brad')>"
    users_table.api_key = "k101"
    users_table.id = 1
    assert repr(users_table) == "<UserModel(id=1, name='Brad', api_key='k101')>"
