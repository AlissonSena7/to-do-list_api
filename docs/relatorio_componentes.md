# Relatório Técnico — Principais Componentes da API To-Do List

Este relatório apresenta, de forma estruturada e aplicada ao código real deste repositório, os principais conceitos de arquitetura web, validação, segurança, concorrência assíncrona, testes e containerização utilizados na **To-Do List API**.

---

## 1. Arquitetura Web, REST, HTTP, Python e FastAPI

### 1.1 Arquitetura Web em Camadas
A aplicação segue o modelo **cliente-servidor** organizado em camadas com responsabilidade única dentro de `src/todo_list_api/`:

```mermaid
flowchart LR
    Client["Cliente HTTP (Swagger / httpx / Front)"] --> Router["Routers (HTTP / Rotas)"]
    Router --> Schema["Schemas Pydantic (Validação)"]
    Router --> Auth["Auth / Security (JWT + Argon2)"]
    Router --> Service["Services (Regras de Negócio)"]
    Service --> Repo["Repositories (SQLAlchemy Async)"]
    Repo --> Model["Models ORM (Usuario / Tarefa)"]
    Model --> DB["PostgreSQL / SQLite"]
```

- **Routers (`routers/`)**: recebem requisições HTTP, extraem parâmetros (`Path`, `Query`, corpo JSON, token Bearer) e devolvem respostas serializadas.
- **Schemas (`schemas/`)**: definem os contratos de entrada e saída e validam dados antes de tocar o banco.
- **Services (`services/`)**: concentram regras de negócio (ex.: validação de período `data_inicio <= data_fim` e tradução de ausência de registro para `404`).
- **Repositories (`repositories/`)**: isolam as consultas SQLAlchemy (filtros combináveis, ordenação, paginação e `rollback` em `IntegrityError`).
- **Models (`models/`)**: mapeiam tabelas, restrições (`CheckConstraint`, `ForeignKey`) e relacionamentos 1:N.

### 1.2 REST (*Representational State Transfer*)
A API adota os princípios REST:
- **Recursos bem definidos por URI**: `/usuarios/`, `/tarefas/`, `/tarefas/{tarefa_id}`.
- **Stateless (sem estado no servidor)**: cada requisição autenticada carrega seu próprio token JWT no cabeçalho `Authorization: Bearer <token>`.
- **Interface uniforme**: uso semântico dos verbos HTTP e representação padronizada em JSON.

### 1.3 Protocolo HTTP (Verbos, Cabeçalhos e Status Codes)
| Verbo | Rota | Papel | Status de Sucesso | Erros Comuns |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/usuarios/`, `/tarefas/` | Criar recurso | `201 Created` | `409 Conflict`, `422` |
| `POST` | `/auth/token` | Emitir token JWT | `200 OK` | `401 Unauthorized` |
| `GET` | `/tarefas/`, `/tarefas/{id}` | Consultar lista ou item | `200 OK` | `400`, `401`, `404`, `422` |
| `PUT` | `/tarefas/{id}`, `/usuarios/{id}` | Substituição completa | `200 OK` | `401`, `403`, `404`, `409`, `422` |
| `PATCH` | `/tarefas/{id}` | Atualização parcial | `200 OK` | `401`, `404`, `422` |
| `DELETE` | `/tarefas/{id}`, `/usuarios/{id}` | Remoção de recurso | `200 OK` (`Mensagem`) | `401`, `403`, `404` |

Cabeçalhos críticos utilizados: `Content-Type: application/json`, `application/x-www-form-urlencoded` (OAuth2 login), `Authorization: Bearer <jwt>` e `WWW-Authenticate: Bearer` (exigido pelo padrão HTTP nas respostas `401`).

### 1.4 Python 3.14+ e FastAPI
- **Python 3.14+** fornece recursos modernos usados em todo o código: sintaxe `type Alias = ...`, `StrEnum`, tipagem nativa `list[str]` / `X | None` e `MappedAsDataclass`.
- **FastAPI** opera sobre **ASGI** (Starlette + Uvicorn), utilizando as anotações de tipo do Python para validar entradas, injetar dependências (`Depends`) e gerar automaticamente a especificação **OpenAPI** (`/openapi.json`, `/docs`, `/redoc`).

---

## 2. Schemas Pydantic, `Field`, `Annotated`, `Query` e `Path`

### 2.1 Schemas Pydantic v2 (`src/todo_list_api/schemas/`)
O **Pydantic v2** separa o que entra na API do que sai dela e do modelo ORM:
- `ConfigDict(from_attributes=True)`: permite converter diretamente objetos SQLAlchemy (`Tarefa`, `Usuario`) em `TarefaResponse` / `UsuarioResponse` sem expor campos sensíveis como `senha_hash`.
- `ConfigDict(extra="forbid")` em `FiltroPagina` e `FiltroTarefa`: rejeita automaticamente parâmetros desconhecidos (ex.: `?foo=bar`) com `422 Unprocessable Content`.
- `@field_validator`: normaliza `titulo` (rejeitando strings só com espaços) e `tags` (remove duplicatas e valida limite de 30 caracteres).

### 2.2 `Field`
`Field(...)` anexa regras declarativas de validação e documentação OpenAPI diretamente aos atributos dos schemas:
```python
titulo: str = Field(..., min_length=1, max_length=100, description="Título da tarefa")
descricao: str = Field(default="", max_length=500, description="Descrição detalhada")
tags: list[str] = Field(default_factory=list, description="Lista de tags da tarefa")
pagina: int = Field(1, ge=1)
limite: int = Field(10, ge=1, le=100)
```

### 2.3 `Annotated` e Aliases `type`
`Annotated[Tipo, Metadado]` combina o tipo estático com instruções de runtime para o FastAPI sem poluir valores padrão das funções (atendendo à regra `FAST` do Ruff):
- `type SessionDep = Annotated[AsyncSession, Depends(get_db)]` (`src/todo_list_api/db/session.py`)
- `type CurrentUser = Annotated[Usuario, Depends(get_current_user)]` (`src/todo_list_api/auth.py`)
- `type OAuth2Form = Annotated[OAuth2PasswordRequestForm, Depends()]` (`src/todo_list_api/routers/auth.py`)
- `type TarefaIdPath = Annotated[int, Path(ge=1, description="Identificador único da tarefa")]` (`src/todo_list_api/routers/tarefas.py`)

### 2.4 `Query` vs `Path`
- **`Path`**: valida segmentos obrigatórios da URL (ex.: `/tarefas/{tarefa_id}`). Com `Path(ge=1)`, chamadas como `GET /tarefas/0` ou `DELETE /usuarios/0` falham imediatamente com `422`.
- **`Query`**: valida parâmetros após `?` na URL. Ao usar `filtro: Annotated[FiltroTarefa, Query()]`, todos os filtros (`concluida`, `tag`, `titulo`, `data_inicio`, `data_fim`, `ordenar_por`, `ordem`, `pagina`, `limite`) são validados em um único schema reutilizável.

---

## 3. Hash de Senhas, Login, Token JWT e Rotas Protegidas

### 3.1 Hash de Senhas com Argon2 (`src/todo_list_api/security.py`)
Senhas **nunca** são armazenadas em texto puro nem com criptografia reversível. O módulo `security.py` isola apenas funções de senha usando **`pwdlib` com Argon2id** (`PasswordHash.recommended()`):
- Gera *salt* aleatório por senha (duas senhas iguais produzem hashes `$argon2id$...` distintos).
- É resistente a ataques de força bruta por GPU/ASIC (*memory-hard*).
- Re-hasheia a senha tanto no `POST /usuarios/` quanto no `PUT /usuarios/{usuario_id}`.

### 3.2 Login OAuth2 (`src/todo_list_api/routers/auth.py`)
O endpoint `POST /auth/token` recebe `OAuth2PasswordRequestForm` (`username` = e-mail, `password` = senha) em `application/x-www-form-urlencoded`.
- Se o e-mail não existir **ou** a senha não bater com `verify_password`, retorna a **mesma mensagem genérica** (`401`: `"E-mail ou senha incorretos"`), evitando enumeração de contas cadastradas.

### 3.3 Token JWT (`src/todo_list_api/auth.py`)
Um **JSON Web Token (JWT)** possui três partes separadas por ponto (`Header.Payload.Signature`):
- **Payload**: carrega `sub` (sempre convertido para `str`, identificando o usuário) e `exp` (timestamp de expiração em **UTC** usando `ACCESS_TOKEN_EXPIRE_MINUTES`).
- **Assinatura**: assinada com `HS256` e `SECRET_KEY` carregada do `.env` (mínimo 32 bytes hex).
- **Validação segura**: `jwt.decode` captura `jwt.InvalidTokenError` (classe-mãe de `ExpiredSignatureError`, `InvalidSignatureError` e `DecodeError`), garantindo que token expirado ou adulterado retorne **`401 Unauthorized`** e nunca `500`.

### 3.4 Rotas Protegidas (`401`, `403` e Isolamento `404`)
```mermaid
sequenceDiagram
    actor Cliente
    participant API as FastAPI (CurrentUser)
    participant DB as Banco Async

    Cliente->>API: GET /tarefas/5 (Authorization: Bearer <token>)
    API->>API: Decodifica JWT (401 se ausente, inválido ou expirado)
    API->>DB: Busca Usuario por sub (401 se não existir)
    API->>DB: SELECT * FROM tarefas WHERE id=5 AND usuario_id=usuario.id
    alt Tarefa pertence ao usuário
        DB-->>API: Tarefa
        API-->>Cliente: 200 OK
    else Não existe ou pertence a outro usuário
        DB-->>API: None
        API-->>Cliente: 404 Not Found (evita enumeração de IDs)
    end
```

- **`401 Unauthorized`**: usuário não autenticado (sem token, token inválido ou expirado).
- **`403 Forbidden`**: usuário autenticado, porém sem permissão (ex.: `PUT`/`DELETE /usuarios/{id}` de outro usuário).
- **`404 Not Found` por isolamento**: nas rotas de `/tarefas/{id}`, toda consulta filtra por `(Tarefa.id == tarefa_id, Tarefa.usuario_id == usuario.id)`, impedindo que um usuário descubra se o ID pertence a outra conta.

---

## 4. Loop de Eventos, SQLAlchemy Async e `pytest-asyncio`

### 4.1 Loop de Eventos (`asyncio`)
Em servidores ASGI como o **Uvicorn**, um único **loop de eventos** coordena centenas ou milhares de requisições concorrentes de forma cooperativa:
- Quando uma rota `async def` encontra um `await` (ex.: consulta ao banco), ela cede controle ao loop de eventos, que passa a atender outra requisição enquanto a operação de I/O aguarda resposta.
- Nunca se deve executar chamadas bloqueantes de I/O (como drivers síncronos) dentro de `async def`, pois isso trava o loop inteiro.

### 4.2 SQLAlchemy Async (`src/todo_list_api/db/session.py`)
A camada de persistência utiliza a API assíncrona oficial do SQLAlchemy 2.0 (`sqlalchemy[asyncio]`):
- `create_async_engine(settings.async_database_url)` converte automaticamente `sqlite:///` para `sqlite+aiosqlite:///` (local) e mantém `postgresql+psycopg://` (que suporta modo assíncrono nativamente).
- `async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)` evita expiração implícita de atributos após `await db.commit()`.
- Em `models/usuario.py`, `relationship(..., lazy="selectin")` garante carregamento explícito assíncrono e evita o erro clássico `MissingGreenlet`.
- No `lifespan` (`main.py`), `async with engine.begin() as conn: await conn.run_sync(Base.metadata.create_all)` inicializa tabelas e `await engine.dispose()` libera o pool no encerramento.

### 4.3 `pytest-asyncio` (`pyproject.toml` e `tests/`)
Configurado em `pyproject.toml`:
```toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "function"
```
- Permite escrever fixtures e testes diretamente como `async def test_...` sem repetir `@pytest.mark.asyncio`.
- O cliente de testes usa `httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test")`, exercitando o mesmo loop de eventos ASGI da aplicação real com `AsyncSession`.

---

## 5. `Dockerfile`, Imagem, Docker Compose e PostgreSQL nos Testes

### 5.1 Imagem Docker e `Dockerfile` (`Dockerfile` + `.dockerignore` + `entrypoint.sh`)
Uma **Imagem Docker** é um pacote imutável composto por camadas (*layers*) empilhadas a partir das instruções do **`Dockerfile`**:
- **Multi-stage build**: o estágio `builder` (`ghcr.io/astral-sh/uv:python3.14-bookworm-slim`) instala as dependências em `/app/.venv` usando `uv sync --frozen --no-dev`; o estágio final `runtime` (`python:3.14-slim-bookworm`) copia apenas o necessário, reduzindo o tamanho final da imagem.
- **Cache de camadas**: `pyproject.toml` e `uv.lock` são copiados antes de `src/`, evitando reinstalar pacotes a cada alteração de código.
- **Segurança e observabilidade**: executa como usuário não-root (`appuser`), possui `HEALTHCHECK` apontando para `GET /` e usa `entrypoint.sh` para rodar `alembic upgrade head` antes de subir o `uvicorn`.
- **`.dockerignore`**: impede que `.venv`, `.env`, `.git`, `todo.db` e caches entrem no contexto de build.

### 5.2 Docker Compose (`compose.yaml`)
O **Docker Compose** orquestra os containers da aplicação com um único comando (`docker compose up --build`):
- Serviço **`db`**: `postgres:17-alpine` com volume nomeado `postgres_data` (persistência entre reinícios) e `healthcheck` via `pg_isready`.
- Serviço **`api`**: constrói o `Dockerfile`, aguarda `db` com `depends_on: db: condition: service_healthy`, injeta `DATABASE_URL=postgresql+psycopg://...@db:5432/...` pela rede interna do Compose e expõe a porta `8000`.

### 5.3 PostgreSQL nos Testes (`tests/conftest.py`)
O projeto suporta dois modos de execução na suíte `pytest`:
1. **Padrão rápido (SQLite Async em memória)**: `uv run task test` usa `sqlite+aiosqlite:///:memory:` com `PRAGMA foreign_keys=ON` (ideal para feedback instantâneo durante o desenvolvimento).
2. **PostgreSQL real nos testes** (validando `ARRAY(String(30))`, `unnest(tarefas.tags)`, `ILIKE` e `TIMESTAMPTZ` nativo):
   - Via **Testcontainers** (sobe um container `postgres:17-alpine` efêmero automaticamente):
     ```powershell
     $env:USE_POSTGRES_TESTS="1"; uv run task test
     ```
   - Ou apontando para um banco PostgreSQL já em execução (ex.: do Compose):
     ```powershell
     $env:TEST_DATABASE_URL="postgresql+psycopg://todo_user:todo_password@localhost:5432/todo_db"; uv run task test
     ```

---

## 6. Tabela Síntese de Referência Rápida

| Componente | Papel Principal | Onde está no Projeto |
| :--- | :--- | :--- |
| Arquitetura Web & REST | Separação em camadas + recursos HTTP *stateless* | `src/todo_list_api/` e `docs/ciclo_http_crud.md` |
| HTTP (Verbos & Status) | Contrato de comunicação (`200`, `201`, `400`, `401`, `403`, `404`, `409`, `422`) | `src/todo_list_api/routers/` |
| Python & FastAPI | Tipagem estrita, ASGI, OpenAPI automático, `lifespan` | `src/todo_list_api/main.py` |
| Schemas Pydantic & `Field` | Validação de entrada/saída, `extra="forbid"`, `from_attributes` | `src/todo_list_api/schemas/` |
| `Annotated`, `Query`, `Path` | Injeção de dependências limpa e validação de URL/filtros | `db/session.py`, `auth.py`, `routers/` |
| Hash de Senhas (Argon2) | Proteção irreversível de credenciais | `src/todo_list_api/security.py` |
| Login & Token JWT | OAuth2 Password Flow (`/auth/token`) + assinatura `HS256` | `src/todo_list_api/auth.py`, `routers/auth.py` |
| Rotas Protegidas | `CurrentUser`, `401`, `403` e isolamento `404` por dono | `routers/usuarios.py`, `routers/tarefas.py` |
| Loop de Eventos & SQLAlchemy Async | Concorrência cooperativa com `AsyncSession` e `aiosqlite`/`psycopg` | `db/session.py`, `repositories/`, `services/` |
| `pytest-asyncio` | Testes assíncronos com `httpx.AsyncClient` e `ASGITransport` | `pyproject.toml`, `tests/` |
| `Dockerfile`, Imagem & Compose | Build multi-stage com `uv` + orquestração `api` + `postgres` | `Dockerfile`, `.dockerignore`, `entrypoint.sh`, `compose.yaml` |
| PostgreSQL nos Testes | Validação real de dialeto via `testcontainers` ou `TEST_DATABASE_URL` | `tests/conftest.py` |
