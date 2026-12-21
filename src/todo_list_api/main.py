from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from todo_list_api.core.config import settings
from todo_list_api.db.base import Base
from todo_list_api.db.session import engine
from todo_list_api.routers.auth import router as auth_router
from todo_list_api.routers.tarefas import router as tarefas_router
from todo_list_api.routers.usuarios import router as usuarios_router

STATIC_DIR = Path(__file__).resolve().parent / "static"

OPENAPI_TAGS = [
    {"name": "Health", "description": "Verificação de status e acesso à interface web."},
    {"name": "auth", "description": "Autenticação OAuth2 Password Flow e emissão de JWT."},
    {"name": "usuarios", "description": "Cadastro, consulta e gestão de usuários com Argon2."},
    {
        "name": "tarefas",
        "description": "CRUD autenticado, PATCH, filtros, ordenação, paginação e período.",
    },
]


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Garante que as tabelas existam ao inicializar e libera o pool ao encerrar."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "API REST assíncrona para gerenciamento de lista de tarefas (**To-Do List**).\n\n"
        "- Interface Web interativa disponível em [`/ui`](/ui)\n"
        "- Autenticação via **JWT Bearer** (`/auth/token`) com senhas em **Argon2**"
    ),
    openapi_tags=OPENAPI_TAGS,
    swagger_ui_parameters={
        "persistAuthorization": True,
        "docExpansion": "list",
        "filter": True,
    },
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.include_router(auth_router)
app.include_router(usuarios_router)
app.include_router(tarefas_router)


@app.get("/", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Endpoint raiz para verificação de disponibilidade da API."""
    return {
        "status": "ok",
        "mensagem": "API de Lista de Tarefas em execução.",
        "ui": "/ui",
        "docs": "/docs",
    }


@app.get("/ui", include_in_schema=False)
async def web_ui() -> FileResponse:
    """Serve a interface web interativa da lista de tarefas."""
    return FileResponse(STATIC_DIR / "index.html")
