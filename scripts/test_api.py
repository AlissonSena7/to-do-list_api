import os
import sys
from datetime import UTC, datetime

import httpx

BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")


def executar_testes() -> None:
    """Executa uma bateria de testes ponta a ponta contra a API em execução."""
    criadas: list[int] = []

    with httpx.Client(base_url=BASE_URL, timeout=10.0) as client:
        try:
            print(f"Testando API em {BASE_URL}...\n")

            health = client.get("/")
            assert health.status_code == 200, f"Health check falhou: {health.text}"
            print("[OK] GET / ->", health.json())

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

            for payload in exemplos:
                res = client.post("/tarefas", json=payload)
                assert res.status_code == 201, f"Falha ao criar tarefa: {res.text}"
                tarefa = res.json()
                criadas.append(tarefa["id"])
                assert tarefa["concluida"] is False
                assert tarefa["data_criacao"] is not None
                assert tarefa["data_atualizacao"] is not None
            print(f"[OK] POST /tarefas -> {len(criadas)} tarefas criadas (IDs: {criadas})")

            primeira_id = criadas[0]
            detalhe = client.get(f"/tarefas/{primeira_id}")
            assert detalhe.status_code == 200
            assert detalhe.json()["titulo"] == "Estudar Python"
            print(f"[OK] GET /tarefas/{primeira_id} -> {detalhe.json()['titulo']}")

            nao_existe = client.get("/tarefas/999999")
            assert nao_existe.status_code == 404
            print("[OK] GET /tarefas/999999 -> 404 Not Found")

            atualizada = client.put(
                f"/tarefas/{primeira_id}",
                json={
                    "titulo": "Estudar Python Avançado",
                    "descricao": "Revisar tipagem e testes",
                    "concluida": True,
                    "tags": ["python", "testes"],
                },
            )
            assert atualizada.status_code == 200
            assert atualizada.json()["concluida"] is True
            print(f"[OK] PUT /tarefas/{primeira_id} -> concluida=True")

            filtradas_concluida = client.get("/tarefas", params={"concluida": True})
            assert filtradas_concluida.status_code == 200
            assert any(t["id"] == primeira_id for t in filtradas_concluida.json()["tarefas"])
            print("[OK] GET /tarefas?concluida=true")

            filtradas_tag = client.get("/tarefas", params={"tag": "python"})
            assert filtradas_tag.status_code == 200
            assert filtradas_tag.json()["total"] >= 2
            print("[OK] GET /tarefas?tag=python")

            filtradas_titulo = client.get("/tarefas", params={"titulo": "FastAPI"})
            assert filtradas_titulo.status_code == 200
            assert any(t["titulo"] == "Estudar FastAPI" for t in filtradas_titulo.json()["tarefas"])
            print("[OK] GET /tarefas?titulo=FastAPI")

            ordenadas = client.get(
                "/tarefas",
                params={
                    "concluida": False,
                    "tag": "python",
                    "ordenar_por": "data_criacao",
                    "ordem": "desc",
                    "pagina": 1,
                    "limite": 10,
                },
            )
            assert ordenadas.status_code == 200
            print("[OK] GET /tarefas (filtros combinados + ordenação + paginação)")

            hoje = datetime.now(UTC).date().isoformat()
            por_periodo = client.get(
                "/tarefas",
                params={"data_inicio": hoje, "data_fim": hoje},
            )
            assert por_periodo.status_code == 200
            assert por_periodo.json()["total"] >= len(criadas)
            print(f"[OK] GET /tarefas?data_inicio={hoje}&data_fim={hoje}")

            print("\nTodos os testes ao vivo passaram com sucesso!")
        finally:
            for tarefa_id in criadas:
                del_res = client.delete(f"/tarefas/{tarefa_id}")
                assert del_res.status_code == 200, f"Falha ao excluir tarefa: {del_res.text}"
                assert del_res.json() == {"message": "Tarefa removida"}
                print(f"[CLEANUP] DELETE /tarefas/{tarefa_id} -> 200 OK ({del_res.json()})")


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
