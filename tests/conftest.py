import os
from collections.abc import AsyncGenerator, Callable, Generator
from contextlib import AbstractContextManager, contextmanager
from datetime import UTC, datetime
from http import HTTPStatus
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from todo_list_api.db.base import Base
from todo_list_api.db.session import get_db
from todo_list_api.main import app
from todo_list_api.models import Usuario
from todo_list_api.security import get_password_hash

DEFAULT_MOCK_TIME = datetime(2026, 9, 9, 8, 30, 0, tzinfo=UTC)


@pytest.fixture(scope="session")
def test_database_url() -> Generator[str]:
    """Define o banco dos testes: PostgreSQL via env/testcontainers ou SQLite async."""
    custom_url = os.getenv("TEST_DATABASE_URL")
    if custom_url:
        yield custom_url
        return

    if os.getenv("USE_POSTGRES_TESTS") == "1":
        from testcontainers.postgres import PostgresContainer  # noqa: PLC0415

        with PostgresContainer("postgres:17-alpine", driver="psycopg") as postgres:
            yield postgres.get_connection_url()
            return

    yield "sqlite+aiosqlite:///:memory:"


@pytest.fixture
async def session(test_database_url: str) -> AsyncGenerator[AsyncSession]:
    """Cria um banco assíncrono isolado por teste com foreign keys habilitadas."""
    is_sqlite = test_database_url.startswith("sqlite")
    engine_kwargs: dict[str, Any] = {}
    if is_sqlite:
        engine_kwargs["poolclass"] = StaticPool

    engine = create_async_engine(test_database_url, **engine_kwargs)

    if is_sqlite:

        @event.listens_for(engine.sync_engine, "connect")
        def _ativar_foreign_keys(dbapi_connection: Any, _connection_record: Any) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with session_factory() as db:
        yield db

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
def db_session(session: AsyncSession) -> AsyncSession:
    """Alias retrocompatível para a fixture `session`."""
    return session


@pytest.fixture
async def client(session: AsyncSession) -> AsyncGenerator[AsyncClient]:
    """Retorna um `httpx.AsyncClient` acoplado ao ASGI da API com `get_db` sobrescrito."""

    async def override_get_db() -> AsyncGenerator[AsyncSession]:
        yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client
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
async def usuario(session: AsyncSession) -> Usuario:
    """Cria e persiste um usuário padrão para testes de autenticação/autorização."""
    senha_plana = "senha_segura_123"
    novo_usuario = Usuario(
        nome="Alice Silva",
        email="alice@example.com",
        senha_hash=get_password_hash(senha_plana),
    )
    session.add(novo_usuario)
    await session.commit()
    await session.refresh(novo_usuario)
    novo_usuario.clean_password = senha_plana  # type: ignore[attr-defined]
    return novo_usuario


@pytest.fixture
async def outro_usuario(session: AsyncSession) -> Usuario:
    """Cria e persiste um segundo usuário para testes de permissão e conflito."""
    senha_plana = "outra_senha_456"
    segundo_usuario = Usuario(
        nome="Bob Souza",
        email="bob@example.com",
        senha_hash=get_password_hash(senha_plana),
    )
    session.add(segundo_usuario)
    await session.commit()
    await session.refresh(segundo_usuario)
    segundo_usuario.clean_password = senha_plana  # type: ignore[attr-defined]
    return segundo_usuario


@pytest.fixture
async def token(client: AsyncClient, usuario: Usuario) -> str:
    """Autentica o usuário padrão via `POST /auth/token` e retorna o JWT."""
    response = await client.post(
        "/auth/token",
        data={
            "username": usuario.email,
            "password": usuario.clean_password,  # type: ignore[attr-defined]
        },
    )
    assert response.status_code == HTTPStatus.OK
    return response.json()["access_token"]


@pytest.fixture
async def outro_token(client: AsyncClient, outro_usuario: Usuario) -> str:
    """Autentica o segundo usuário via `POST /auth/token` e retorna o JWT."""
    response = await client.post(
        "/auth/token",
        data={
            "username": outro_usuario.email,
            "password": outro_usuario.clean_password,  # type: ignore[attr-defined]
        },
    )
    assert response.status_code == HTTPStatus.OK
    return response.json()["access_token"]
