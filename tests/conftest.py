from collections.abc import Callable, Generator
from contextlib import AbstractContextManager, contextmanager
from datetime import UTC, datetime
from http import HTTPStatus
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from todo_list_api.db.base import Base
from todo_list_api.db.session import get_db
from todo_list_api.main import app
from todo_list_api.models import Usuario
from todo_list_api.security import get_password_hash

DEFAULT_MOCK_TIME = datetime(2026, 9, 9, 8, 30, 0, tzinfo=UTC)


@pytest.fixture
def session() -> Generator[Session]:
    """Cria um banco SQLite em memória isolado com foreign keys habilitadas."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _ativar_foreign_keys(dbapi_connection: Any, _connection_record: Any) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)

    with Session(engine) as db:
        yield db

    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture
def db_session(session: Session) -> Session:
    """Alias retrocompatível para a fixture `session`."""
    return session


@pytest.fixture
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


@pytest.fixture
def mock_db_time() -> Callable[..., AbstractContextManager[datetime]]:
    """Fornece o gerenciador de contexto `_mock_db_time` como fixture."""
    return _mock_db_time


@pytest.fixture
def usuario(session: Session) -> Usuario:
    """Cria e persiste um usuário padrão para testes de autenticação/autorização."""
    senha_plana = "senha_segura_123"
    novo_usuario = Usuario(
        nome="Alice Silva",
        email="alice@example.com",
        senha_hash=get_password_hash(senha_plana),
    )
    session.add(novo_usuario)
    session.commit()
    session.refresh(novo_usuario)
    novo_usuario.clean_password = senha_plana  # type: ignore[attr-defined]
    return novo_usuario


@pytest.fixture
def outro_usuario(session: Session) -> Usuario:
    """Cria e persiste um segundo usuário para testes de permissão e conflito."""
    senha_plana = "outra_senha_456"
    segundo_usuario = Usuario(
        nome="Bob Souza",
        email="bob@example.com",
        senha_hash=get_password_hash(senha_plana),
    )
    session.add(segundo_usuario)
    session.commit()
    session.refresh(segundo_usuario)
    segundo_usuario.clean_password = senha_plana  # type: ignore[attr-defined]
    return segundo_usuario


@pytest.fixture
def token(client: TestClient, usuario: Usuario) -> str:
    """Autentica o usuário padrão via `POST /auth/token` e retorna o JWT."""
    response = client.post(
        "/auth/token",
        data={
            "username": usuario.email,
            "password": usuario.clean_password,  # type: ignore[attr-defined]
        },
    )
    assert response.status_code == HTTPStatus.OK
    return response.json()["access_token"]


@pytest.fixture
def outro_token(client: TestClient, outro_usuario: Usuario) -> str:
    """Autentica o segundo usuário via `POST /auth/token` e retorna o JWT."""
    response = client.post(
        "/auth/token",
        data={
            "username": outro_usuario.email,
            "password": outro_usuario.clean_password,  # type: ignore[attr-defined]
        },
    )
    assert response.status_code == HTTPStatus.OK
    return response.json()["access_token"]
