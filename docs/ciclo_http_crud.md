# Ciclo de Requisição e Resposta HTTP (CRUD)

Este documento descreve o fluxo completo de uma requisição HTTP na **To-Do List API**, desde o cliente até o banco de dados e o retorno da resposta.

## Diagrama de Sequência

```mermaid
sequenceDiagram
    autonumber
    actor Cliente as Cliente HTTP (Swagger / httpx)
    participant Router as FastAPI Router (/tarefas)
    participant Schema as Pydantic v2 (Schemas)
    participant Service as TarefaService (Regras)
    participant Repo as TarefaRepository (SQLAlchemy 2.0)
    participant DB as Banco (PostgreSQL / SQLite)

    Note over Cliente,DB: CREATE — POST /tarefas
    Cliente->>Router: POST /tarefas (JSON: titulo, descricao, tags)
    Router->>Schema: Valida TarefaCreate (422 se inválido)
    Schema-->>Router: Dados validados
    Router->>Service: criar_tarefa(db, dados)
    Service->>Repo: criar(db, dados)
    Repo->>DB: INSERT INTO tarefas (...) RETURNING id, data_criacao, data_atualizacao
    DB-->>Repo: Registro persistido
    Repo-->>Router: Tarefa ORM -> TarefaResponse
    Router-->>Cliente: 201 Created + JSON da Tarefa

    Note over Cliente,DB: READ — GET /tarefas e GET /tarefas/{id}
    Cliente->>Router: GET /tarefas?concluida=...&tag=...&pagina=1&limite=10
    Router->>Service: listar_tarefas(db, filtros, ordenação, paginação)
    Service->>Repo: SELECT COUNT(*) e SELECT ... ORDER BY ... OFFSET/LIMIT
    Repo->>DB: Executa consultas
    DB-->>Repo: Total + lista de Tarefa
    Repo-->>Router: TarefaListResponse
    Router-->>Cliente: 200 OK + {pagina, limite, total, tarefas}

    Note over Cliente,DB: UPDATE — PUT /tarefas/{id}
    Cliente->>Router: PUT /tarefas/{id} (JSON: titulo, descricao, concluida, tags)
    Router->>Schema: Valida TarefaUpdate (422 se inválido)
    Router->>Service: atualizar_tarefa(db, id, dados)
    Service->>Repo: Busca por ID (404 se não existir) e UPDATE tarefas
    Repo->>DB: UPDATE tarefas SET ..., data_atualizacao = CURRENT_TIMESTAMP
    DB-->>Repo: Tarefa atualizada
    Router-->>Cliente: 200 OK + JSON atualizado

    Note over Cliente,DB: DELETE — DELETE /tarefas/{id}
    Cliente->>Router: DELETE /tarefas/{id}
    Router->>Service: excluir_tarefa(db, id)
    Service->>Repo: Busca por ID (404 se não existir) e DELETE
    Repo->>DB: DELETE FROM tarefas WHERE id = :id
    DB-->>Repo: Removido
    Router-->>Cliente: 204 No Content
```

## Mapa HTTP ↔ Status Codes

| Operação CRUD | Método e Rota | Entrada | Sucesso | Erros Tratados |
| :--- | :--- | :--- | :--- | :--- |
| **Create** | `POST /tarefas` | JSON (`TarefaCreate`) | `201 Created` | `422 Unprocessable Entity` |
| **Read (Lista)** | `GET /tarefas` | Query Params (`concluida`, `tag`, `titulo`, `data_inicio`, `data_fim`, `ordenar_por`, `ordem`, `pagina`, `limite`) | `200 OK` | `400 Bad Request` (`data_inicio > data_fim`), `422` |
| **Read (Item)** | `GET /tarefas/{id}` | Path Param (`id: int`) | `200 OK` | `404 Not Found`, `422` |
| **Update** | `PUT /tarefas/{id}` | Path Param + JSON (`TarefaUpdate`) | `200 OK` | `404 Not Found`, `422` |
| **Delete** | `DELETE /tarefas/{id}` | Path Param (`id: int`) | `204 No Content` | `404 Not Found`, `422` |
