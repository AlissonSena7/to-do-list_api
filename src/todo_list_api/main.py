from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from todo_list_api.core.config import settings
from todo_list_api.db.base import Base
from todo_list_api.db.session import engine
from todo_list_api.routers.auth import router as auth_router
from todo_list_api.routers.tarefas import router as tarefas_router
from todo_list_api.routers.usuarios import router as usuarios_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Garante que as tabelas existam ao inicializar a aplicação."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="API REST para gerenciamento de lista de tarefas (To-Do List).",
    lifespan=lifespan,
)

app.include_router(auth_router)
app.include_router(usuarios_router)
app.include_router(tarefas_router)


@app.get("/", tags=["Health"])
def health_check() -> dict[str, str]:
    """Endpoint raiz para verificação de disponibilidade da API."""
    return {"status": "ok", "mensagem": "API de Lista de Tarefas em execução."}
