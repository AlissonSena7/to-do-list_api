from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from todo_list_api.core.config import settings

engine = create_async_engine(
    settings.async_database_url,
    echo=settings.debug,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession]:
    """Fornece uma sessão assíncrona de banco de dados por requisição."""
    async with AsyncSessionLocal() as session:
        yield session


type SessionDep = Annotated[AsyncSession, Depends(get_db)]
