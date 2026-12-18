from collections.abc import Callable, Generator
from contextlib import AbstractContextManager, contextmanager
from datetime import UTC, datetime
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from todo_list_api.db.base import Base
from todo_list_api.db.session import get_db
from todo_list_api.main import app

DEFAULT_MOCK_TIME = datetime(2026, 9, 9, 8, 30, 0, tzinfo=UTC)


@pytest.fixture()
def session() -> Generator[Session]:
    """Cria um banco SQLite em memória isolado para cada teste."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        yield db

    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def db_session(session: Session) -> Session:
    """Alias retrocompatível para a fixture `session`."""
    return session


@pytest.fixture()
def client(session: Session) -> Generator[TestClient]:
    """Retorna um TestClient com a dependência `get_db` sobrescrita."""

    def override_get_db() -> Generator[Session]:
        yield session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@contextmanager
def _mock_db_time(
    *,
    model: type[Base],
    time: datetime = DEFAULT_MOCK_TIME,
) -> Generator[datetime]:
    """Intercepta `before_insert` no modelo para fixar timestamps determinísticos."""

    def fake_time_hook(mapper: Any, connection: Any, target: Any) -> None:
        if hasattr(target, "data_criacao"):
            target.data_criacao = time
        if hasattr(target, "data_atualizacao"):
            target.data_atualizacao = time

    event.listen(model, "before_insert", fake_time_hook)
    try:
        yield time
    finally:
        event.remove(model, "before_insert", fake_time_hook)


@pytest.fixture()
def mock_db_time() -> Callable[..., AbstractContextManager[datetime]]:
    """Fornece o gerenciador de contexto `_mock_db_time` como fixture."""
    return _mock_db_time
