import os
import sys
import uuid
from datetime import UTC, datetime
from http import HTTPStatus

import httpx

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")
MIN_TAREFAS_PYTHON = 2


def _autenticar_usuario_temporario(client: httpx.Client) -> tuple[int, dict[str, str]]:
    email = f"live-{uuid.uuid4().hex[:8]}@example.com"
    senha = "senha_teste_ao_vivo"

    criacao = client.post(
        "/usuarios/",
        json={"nome": "Teste Ao Vivo", "email": email, "senha": senha},
    )
    assert criacao.status_code == HTTPStatus.CREATED, f"Falha ao criar usuário: {criacao.text}"
    usuario_id = criacao.json()["id"]
    print(f"[OK] POST /usuarios/ -> usuário temporário criado (ID: {usuario_id})")

    login = client.post("/auth/token", data={"username": email, "password": senha})
    assert login.status_code == HTTPStatus.OK, f"Falha no login: {login.text}"
    token = login.json()["access_token"]
    print("[OK] POST /auth/token -> JWT obtido")

    headers = {"Authorization": f"Bearer {token}"}
    me = client.get("/usuarios/me", headers=headers)
    assert me.status_code == HTTPStatus.OK
    assert me.json()["id"] == usuario_id
    print(f"[OK] GET /usuarios/me -> {me.json()['email']}")
    return usuario_id, headers


def _criar_exemplos(client: httpx.Client, headers: dict[str, str]) -> list[int]:
    exemplos = [
        {
            "titulo": "Estudar Python",
            "descricao": "Revisar funções e classes",
            "tags": ["python", "estudos"],
        },
        {
            "titulo": "Estudar FastAPI",
            "descricao": "Revisar rotas, parâmetros e respostas",
            "tags": ["python", "fastapi"],
        },
        {
            "titulo": "Organizar banco de dados",
            "descricao": "Rodar migrations do Alembic",
            "tags": ["backend", "sqlalchemy"],
        },
    ]

    criadas: list[int] = []
    for payload in exemplos:
        res = client.post("/tarefas/", json=payload, headers=headers)
        assert res.status_code == HTTPStatus.CREATED, f"Falha ao criar tarefa: {res.text}"
        tarefa = res.json()
        criadas.append(tarefa["id"])
        assert tarefa["concluida"] is False
        assert tarefa["data_criacao"] is not None
        assert tarefa["data_atualizacao"] is not None
    print(f"[OK] POST /tarefas/ -> {len(criadas)} tarefas criadas (IDs: {criadas})")
    return criadas


def _testar_crud_individual(
    client: httpx.Client,
    headers: dict[str, str],
    primeira_id: int,
) -> None:
    detalhe = client.get(f"/tarefas/{primeira_id}", headers=headers)
    assert detalhe.status_code == HTTPStatus.OK
    assert detalhe.json()["titulo"] == "Estudar Python"
    print(f"[OK] GET /tarefas/{primeira_id} -> {detalhe.json()['titulo']}")

    nao_existe = client.get("/tarefas/999999", headers=headers)
    assert nao_existe.status_code == HTTPStatus.NOT_FOUND
    print("[OK] GET /tarefas/999999 -> 404 Not Found")

    atualizada = client.put(
        f"/tarefas/{primeira_id}",
        json={
            "titulo": "Estudar Python Avançado",
            "descricao": "Revisar tipagem e testes",
            "concluida": False,
            "tags": ["python", "testes"],
        },
        headers=headers,
    )
    assert atualizada.status_code == HTTPStatus.OK
    print(f"[OK] PUT /tarefas/{primeira_id} -> {atualizada.json()['titulo']}")

    parcial = client.patch(
        f"/tarefas/{primeira_id}",
        json={"concluida": True},
        headers=headers,
    )
    assert parcial.status_code == HTTPStatus.OK
    assert parcial.json()["concluida"] is True
    print(f"[OK] PATCH /tarefas/{primeira_id} -> concluida=True")


def _testar_filtros_e_periodo(
    client: httpx.Client,
    headers: dict[str, str],
    primeira_id: int,
    total_criadas: int,
) -> None:
    filtradas_concluida = client.get("/tarefas/", params={"concluida": True}, headers=headers)
    assert filtradas_concluida.status_code == HTTPStatus.OK
    assert any(t["id"] == primeira_id for t in filtradas_concluida.json()["tarefas"])
    print("[OK] GET /tarefas/?concluida=true")

    filtradas_tag = client.get("/tarefas/", params={"tag": "python"}, headers=headers)
    assert filtradas_tag.status_code == HTTPStatus.OK
    assert filtradas_tag.json()["total"] >= MIN_TAREFAS_PYTHON
    print("[OK] GET /tarefas/?tag=python")

    filtradas_titulo = client.get("/tarefas/", params={"titulo": "FastAPI"}, headers=headers)
    assert filtradas_titulo.status_code == HTTPStatus.OK
    assert any(t["titulo"] == "Estudar FastAPI" for t in filtradas_titulo.json()["tarefas"])
    print("[OK] GET /tarefas/?titulo=FastAPI")

    ordenadas = client.get(
        "/tarefas/",
        params={
            "concluida": False,
            "tag": "python",
            "ordenar_por": "data_criacao",
            "ordem": "desc",
            "pagina": 1,
            "limite": 10,
        },
        headers=headers,
    )
    assert ordenadas.status_code == HTTPStatus.OK
    print("[OK] GET /tarefas/ (filtros combinados + ordenação + paginação)")

    hoje = datetime.now(UTC).date().isoformat()
    por_periodo = client.get(
        "/tarefas/",
        params={"data_inicio": hoje, "data_fim": hoje},
        headers=headers,
    )
    assert por_periodo.status_code == HTTPStatus.OK
    assert por_periodo.json()["total"] >= total_criadas
    print(f"[OK] GET /tarefas/?data_inicio={hoje}&data_fim={hoje}")


def executar_testes() -> None:
    """Executa uma bateria de testes ponta a ponta contra a API em execução."""
    criadas: list[int] = []
    usuario_id: int | None = None
    headers: dict[str, str] = {}

    with httpx.Client(base_url=BASE_URL, timeout=10.0) as client:
        try:
            print(f"Testando API em {BASE_URL}...\n")

            health = client.get("/")
            assert health.status_code == HTTPStatus.OK, f"Health check falhou: {health.text}"
            print("[OK] GET / ->", health.json())

            usuario_id, headers = _autenticar_usuario_temporario(client)
            criadas = _criar_exemplos(client, headers)
            _testar_crud_individual(client, headers, criadas[0])
            _testar_filtros_e_periodo(client, headers, criadas[0], len(criadas))

            print("\nTodos os testes ao vivo passaram com sucesso!")
        finally:
            for tarefa_id in criadas:
                del_res = client.delete(f"/tarefas/{tarefa_id}", headers=headers)
                assert del_res.status_code == HTTPStatus.OK, (
                    f"Falha ao excluir tarefa: {del_res.text}"
                )
                assert del_res.json() == {"message": "Tarefa removida"}
                print(f"[CLEANUP] DELETE /tarefas/{tarefa_id} -> 200 OK ({del_res.json()})")

            if usuario_id is not None:
                del_user = client.delete(f"/usuarios/{usuario_id}", headers=headers)
                assert del_user.status_code == HTTPStatus.OK, (
                    f"Falha ao excluir usuário temporário: {del_user.text}"
                )
                print(f"[CLEANUP] DELETE /usuarios/{usuario_id} -> 200 OK ({del_user.json()})")


if __name__ == "__main__":
    try:
        executar_testes()
    except httpx.ConnectError:
        print(
            f"Erro: não foi possível conectar em {BASE_URL}. "
            "Inicie a API com: uv run uvicorn todo_list_api.main:app --reload",
            file=sys.stderr,
        )
        sys.exit(1)
