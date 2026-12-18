# To-Do List API

API REST para gerenciamento de lista de tarefas (*To-Do List*) desenvolvida com **FastAPI**, **Pydantic v2**, **SQLAlchemy 2.0** e **Alembic**.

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
│       ├── core/config.py
│       ├── db/
│       ├── models/
│       ├── schemas/
│       ├── repositories/
│       ├── services/
│       └── routers/
└── tests/
    ├── conftest.py
    └── test_tarefas.py
```

## Como Executar

1. Instale as dependências com `uv`:
```bash
uv sync
```

2. (Opcional) Copie `.env.example` para `.env` caso queira customizar a `DATABASE_URL` (padrão: SQLite `sqlite:///./todo.db`).

3. Aplique as migrations do banco de dados:
```bash
uv run alembic upgrade head
```

4. Inicie a API:
```bash
uv run uvicorn todo_list_api.main:app --reload
```

Acesse a documentação interativa em `http://127.0.0.1:8000/docs`.

## Endpoints Principais

- `POST /tarefas` — Cria uma nova tarefa (`id`, `concluida=false`, `data_criacao` e `data_atualizacao` preenchidos automaticamente).
- `GET /tarefas` — Lista tarefas com suporte a:
  - Filtros combináveis: `concluida`, `tag`, `titulo`, `data_inicio`, `data_fim`
  - Ordenação: `ordenar_por` (`id`, `titulo`, `data_criacao`, `data_atualizacao`) e `ordem` (`asc`, `desc`)
  - Paginação: `pagina` e `limite`
- `GET /tarefas/{id}` — Consulta uma tarefa específica.
- `PUT /tarefas/{id}` — Atualiza uma tarefa e renova `data_atualizacao`.
- `DELETE /tarefas/{id}` — Exclui uma tarefa.

## Testes e Lint

Testes automatizados (`pytest`) e lint (`ruff`):
```bash
uv run pytest -v
uv run ruff check src tests scripts migrations/env.py
```

Teste ponta a ponta contra a API em execução (`http://127.0.0.1:8000`):
```bash
uv run python scripts/test_api.py
```
