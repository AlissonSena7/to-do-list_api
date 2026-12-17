from datetime import datetime, timedelta
from time import sleep

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from todo_list_api.models.tarefa import Tarefa, TarefaTag


def _criar_tarefa(
    client: TestClient,
    titulo: str = "Estudar Python",
    descricao: str = "Revisar funções e classes",
    tags: list[str] | None = None,
) -> dict:
    payload = {
        "titulo": titulo,
        "descricao": descricao,
        "tags": tags if tags is not None else ["python", "estudos"],
    }
    response = client.post("/tarefas", json=payload)
    assert response.status_code == 201
    return response.json()


def test_health_check(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_criar_tarefa_campos_automaticos(client: TestClient) -> None:
    dados = _criar_tarefa(
        client,
        titulo="Estudar FastAPI",
        descricao="Revisar criação de APIs REST",
        tags=["python", "fastapi", "python", " backend "],
    )

    assert isinstance(dados["id"], int)
    assert dados["titulo"] == "Estudar FastAPI"
    assert dados["descricao"] == "Revisar criação de APIs REST"
    assert dados["concluida"] is False
    assert dados["tags"] == ["python", "fastapi", "backend"]
    assert dados["data_criacao"] is not None
    assert dados["data_atualizacao"] is not None


def test_obter_tarefa_por_id_e_404(client: TestClient) -> None:
    criada = _criar_tarefa(client)

    ok_response = client.get(f"/tarefas/{criada['id']}")
    assert ok_response.status_code == 200
    assert ok_response.json()["id"] == criada["id"]

    not_found = client.get("/tarefas/9999")
    assert not_found.status_code == 404


def test_atualizar_tarefa_atualiza_data_atualizacao(client: TestClient) -> None:
    criada = _criar_tarefa(client)
    sleep(0.02)

    payload = {
        "titulo": "Estudar FastAPI",
        "descricao": "Estudar rotas, parâmetros e respostas",
        "concluida": True,
        "tags": ["python", "fastapi"],
    }
    response = client.put(f"/tarefas/{criada['id']}", json=payload)
    assert response.status_code == 200

    atualizada = response.json()
    assert atualizada["titulo"] == "Estudar FastAPI"
    assert atualizada["descricao"] == "Estudar rotas, parâmetros e respostas"
    assert atualizada["concluida"] is True
    assert atualizada["tags"] == ["python", "fastapi"]
    assert atualizada["data_criacao"] == criada["data_criacao"]
    assert datetime.fromisoformat(atualizada["data_atualizacao"]) > datetime.fromisoformat(
        criada["data_atualizacao"]
    )

    not_found = client.put("/tarefas/9999", json=payload)
    assert not_found.status_code == 404


def test_excluir_tarefa_e_404(client: TestClient) -> None:
    criada = _criar_tarefa(client)

    delete_response = client.delete(f"/tarefas/{criada['id']}")
    assert delete_response.status_code == 204

    get_response = client.get(f"/tarefas/{criada['id']}")
    assert get_response.status_code == 404

    not_found = client.delete("/tarefas/9999")
    assert not_found.status_code == 404


def test_filtros_individuais_concluida_tag_e_titulo(client: TestClient) -> None:
    t1 = _criar_tarefa(client, titulo="Estudar Python", tags=["python", "estudos"])
    _criar_tarefa(client, titulo="Exercícios de Python", tags=["python"])
    _criar_tarefa(client, titulo="Comprar café", tags=["casa"])

    client.put(
        f"/tarefas/{t1['id']}",
        json={
            "titulo": t1["titulo"],
            "descricao": t1["descricao"],
            "concluida": True,
            "tags": t1["tags"],
        },
    )

    res_concluidas = client.get("/tarefas", params={"concluida": True}).json()
    assert res_concluidas["total"] == 1
    assert res_concluidas["tarefas"][0]["id"] == t1["id"]

    res_pendentes = client.get("/tarefas", params={"concluida": False}).json()
    assert res_pendentes["total"] == 2

    res_tag = client.get("/tarefas", params={"tag": "PYTHON"}).json()
    assert res_tag["total"] == 2

    res_titulo = client.get("/tarefas", params={"titulo": "python"}).json()
    assert res_titulo["total"] == 2
    titulos = {item["titulo"] for item in res_titulo["tarefas"]}
    assert titulos == {"Estudar Python", "Exercícios de Python"}


def test_ordenacao_por_campos_e_direcoes(client: TestClient) -> None:
    t1 = _criar_tarefa(client, titulo="Banana")
    sleep(0.01)
    t2 = _criar_tarefa(client, titulo="Abacaxi")
    sleep(0.01)
    t3 = _criar_tarefa(client, titulo="Cenoura")

    res_titulo_asc = client.get(
        "/tarefas",
        params={"ordenar_por": "titulo", "ordem": "asc"},
    ).json()
    assert [t["titulo"] for t in res_titulo_asc["tarefas"]] == ["Abacaxi", "Banana", "Cenoura"]

    res_titulo_desc = client.get(
        "/tarefas",
        params={"ordenar_por": "titulo", "ordem": "desc"},
    ).json()
    assert [t["titulo"] for t in res_titulo_desc["tarefas"]] == ["Cenoura", "Banana", "Abacaxi"]

    res_criacao_desc = client.get(
        "/tarefas",
        params={"ordenar_por": "data_criacao", "ordem": "desc"},
    ).json()
    assert [t["id"] for t in res_criacao_desc["tarefas"]] == [t3["id"], t2["id"], t1["id"]]


def test_combinacao_de_filtros_e_ordenacao(client: TestClient) -> None:
    t1 = _criar_tarefa(client, titulo="Python Básico", tags=["python"])
    sleep(0.01)
    t2 = _criar_tarefa(client, titulo="Python Avançado", tags=["python"])
    sleep(0.01)
    t3 = _criar_tarefa(client, titulo="Python Concluído", tags=["python"])

    client.put(
        f"/tarefas/{t3['id']}",
        json={
            "titulo": t3["titulo"],
            "descricao": t3["descricao"],
            "concluida": True,
            "tags": t3["tags"],
        },
    )

    response = client.get(
        "/tarefas",
        params={
            "concluida": False,
            "tag": "python",
            "ordenar_por": "data_criacao",
            "ordem": "desc",
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert [item["id"] for item in body["tarefas"]] == [t2["id"], t1["id"]]


def test_paginacao(client: TestClient) -> None:
    for indice in range(1, 16):
        _criar_tarefa(client, titulo=f"Tarefa {indice:02d}")

    pagina_2 = client.get("/tarefas", params={"pagina": 2, "limite": 5}).json()
    assert pagina_2["pagina"] == 2
    assert pagina_2["limite"] == 5
    assert pagina_2["total"] == 15
    assert len(pagina_2["tarefas"]) == 5
    assert [t["titulo"] for t in pagina_2["tarefas"]] == [
        "Tarefa 06",
        "Tarefa 07",
        "Tarefa 08",
        "Tarefa 09",
        "Tarefa 10",
    ]


def test_consulta_por_periodo_e_validacao_datas(
    client: TestClient,
    db_session: Session,
) -> None:
    datas = [
        datetime(2026, 8, 25, 10, 0, 0),
        datetime(2026, 9, 1, 0, 0, 0),
        datetime(2026, 9, 9, 23, 59, 0),
        datetime(2026, 9, 15, 12, 0, 0),
    ]
    for idx, dt in enumerate(datas, start=1):
        tarefa = Tarefa(
            titulo=f"Tarefa {idx}",
            descricao="Teste período",
            concluida=False,
            data_criacao=dt,
            data_atualizacao=dt + timedelta(minutes=1),
            tag_rel=[TarefaTag(nome="periodo")],
        )
        db_session.add(tarefa)
    db_session.commit()

    response = client.get(
        "/tarefas",
        params={"data_inicio": "2026-09-01", "data_fim": "2026-09-09"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 2
    assert [item["titulo"] for item in body["tarefas"]] == ["Tarefa 2", "Tarefa 3"]

    invalido = client.get(
        "/tarefas",
        params={"data_inicio": "2026-09-10", "data_fim": "2026-09-01"},
    )
    assert invalido.status_code == 400
