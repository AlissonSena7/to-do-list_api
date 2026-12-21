ME # To-Do List API

API REST para gerenciamento de lista de tarefas (*To-Do List*) desenvolvida com **FastAPI**, **Pydantic v2**, **SQLAlchemy 2.0**, **Alembic**, **Argon2 (`pwdlib`)** e **JWT (`PyJWT`)**.

## Estrutura do Projeto

```text
todo-list_api/
├── .env.example
├── .gitignore
├── alembic.ini
├── pyproject.toml
├── migrations/
│   ├── env.py
│   └── versions/
├── src/
│   └── todo_list_api/
│       ├── main.py
│       ├── auth.py
│       ├── security.py
│       ├── core/config.py
│       ├── db/
│       ├── models/
│       ├── schemas/
│       ├── repositories/
│       ├── services/
│       └── routers/
├── scripts/
│   └── test_api.py
└── tests/
```

## Como Baixar as Dependências e Executar

1. Caso ainda não tenha o **uv** instalado:
   - Windows (PowerShell):
     ```powershell
     powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
     ```
   - Linux/macOS:
     ```bash
     curl -LsSf https://astral.sh/uv/install.sh | sh
     ```

2. Clone o repositório e baixe todas as dependências (produção e desenvolvimento: FastAPI, SQLAlchemy, Alembic, `psycopg`, `pwdlib[argon2]`, `pyjwt`, `pytest`, `pytest-cov`, `ruff`, `taskipy`, `factory-boy`):
```bash
git clone https://github.com/AlissonSena7/to-do-list_api.git
cd to-do-list_api
uv sync --all-groups
```

3. Copie `.env.example` para `.env` e configure `DATABASE_URL` (padrão local: `sqlite:///./todo.db`) e `SECRET_KEY` (pode gerar uma chave com `uv run python -c "import secrets; print(secrets.token_hex(32))"`).

4. Aplique as migrations do banco de dados:
```bash
uv run alembic upgrade head
```

5. Inicie a API:
```bash
uv run uvicorn todo_list_api.main:app --reload
```

Acesse a documentação interativa em `http://127.0.0.1:8000/docs`.

## Endpoints Principais

### Autenticação e Usuários
- `POST /usuarios/` — Cadastra um novo usuário com senha criptografada em Argon2 (`201 Created` / `409 Conflict`).
- `POST /auth/token` — Autentica via OAuth2 Password Flow (`username` = e-mail) e retorna JWT Bearer (`200 OK` / `401 Unauthorized`).
- `GET /usuarios/` — Lista usuários com paginação (`pagina`, `limite`).
- `GET /usuarios/me` — Retorna os dados do usuário autenticado.
- `PUT /usuarios/{usuario_id}` — Atualiza os dados do próprio usuário autenticado (`403 Forbidden` para outro usuário).
- `DELETE /usuarios/{usuario_id}` — Remove o próprio usuário autenticado e suas tarefas em cascata (`403 Forbidden` para outro usuário).

### Tarefas (todas as rotas exigem token JWT Bearer e isolam dados por usuário)
- `POST /tarefas/` — Cria uma nova tarefa vinculada ao usuário autenticado.
- `GET /tarefas/` — Lista tarefas do usuário com suporte a:
  - Filtros combináveis: `concluida`, `tag`, `titulo`, `data_inicio`, `data_fim`
  - Ordenação: `ordenar_por` (`id`, `titulo`, `data_criacao`, `data_atualizacao`) e `ordem` (`asc`, `desc`)
  - Paginação: `pagina` e `limite`
- `GET /tarefas/{id}` — Consulta uma tarefa específica do usuário (`404` se inexistente ou de outro usuário).
- `PUT /tarefas/{id}` — Atualiza completamente uma tarefa e renova `data_atualizacao`.
- `PATCH /tarefas/{id}` — Atualiza parcialmente os campos informados de uma tarefa e renova `data_atualizacao`.
- `DELETE /tarefas/{id}` — Exclui uma tarefa (`200 OK` com `{"message": "Tarefa removida"}`).

## Como Fazer os Testes

### 1. Suíte completa (lint + testes + cobertura HTML)
```bash
uv run task test
```
Esse comando executa automaticamente:
- `uv run task lint` (Ruff com regras `I`, `F`, `E`, `W`, `PL`, `PT`, `FAST`)
- `pytest -s -x --cov=todo_list_api -vv` (testes unitários e de integração em SQLite em memória)
- `coverage html` (gera o relatório de cobertura em `htmlcov/index.html`)

### 2. Rodar apenas os testes ou um arquivo específico
```bash
uv run pytest -vv
uv run pytest tests/test_tarefas.py -vv
uv run pytest tests/test_auth.py -vv
```

### 3. Lint e formatação separados
```bash
uv run task lint
uv run task format
```

### 4. Teste ponta a ponta contra a API em execução
Em um terminal, suba o servidor:
```bash
uv run uvicorn todo_list_api.main:app --reload
```
Em outro terminal, execute o script de teste ao vivo:
```bash
uv run python scripts/test_api.py
```
