from datetime import datetime, timedelta
from time import sleep

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from todo_list_api.models.tarefa import Tarefa, TarefaTag


def test_criar_tarefa_apenas_com_titulo_usa_defaults(client: TestClient) -> None:
    response = client.post("/tarefas", json={"titulo": "Ler documentação"})
    assert response.status_code == 201

    body = response.json()
    assert body["titulo"] == "Ler documentação"
    assert body["descricao"] == ""
    assert body["tags"] == []
    assert body["concluida"] is False


def test_criar_tarefa_titulo_invalido_retorna_422(client: TestClient) -> None:
    sem_titulo = client.post("/tarefas", json={"descricao": "Sem título"})
    assert sem_titulo.status_code == 422

    titulo_vazio = client.post("/tarefas", json={"titulo": ""})
    assert titulo_vazio.status_code == 422

    titulo_espacos = client.post("/tarefas", json={"titulo": "   "})
    assert titulo_espacos.status_code == 422


def test_parametros_paginacao_e_ordenacao_invalidos_retornam_422(client: TestClient) -> None:
    assert client.get("/tarefas", params={"pagina": 0}).status_code == 422
    assert client.get("/tarefas", params={"limite": 0}).status_code == 422
    assert client.get("/tarefas", params={"limite": 101}).status_code == 422
    assert client.get("/tarefas", params={"ordenar_por": "invalido"}).status_code == 422
    assert client.get("/tarefas", params={"ordem": "aleatorio"}).status_code == 422


def test_atualizar_tarefa_limpando_tags(client: TestClient) -> None:
    criada = client.post(
        "/tarefas",
        json={"titulo": "Com tags", "descricao": "Desc", "tags": ["a", "b"]},
    ).json()

    response = client.put(
        f"/tarefas/{criada['id']}",
        json={
            "titulo": "Sem tags",
            "descricao": "Atualizada",
            "concluida": True,
            "tags": [],
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["tags"] == []
    assert body["concluida"] is True

    por_tag_antiga = client.get("/tarefas", params={"tag": "a"}).json()
    assert por_tag_antiga["total"] == 0


def test_ordenacao_por_data_atualizacao(client: TestClient) -> None:
    t1 = client.post("/tarefas", json={"titulo": "Primeira"}).json()
    sleep(0.02)
    t2 = client.post("/tarefas", json={"titulo": "Segunda"}).json()
    sleep(0.02)

    client.put(
        f"/tarefas/{t1['id']}",
        json={
            "titulo": "Primeira atualizada",
            "descricao": "",
            "concluida": False,
            "tags": [],
        },
    )

    desc = client.get(
        "/tarefas",
        params={"ordenar_por": "data_atualizacao", "ordem": "desc"},
    ).json()
    assert [item["id"] for item in desc["tarefas"]] == [t1["id"], t2["id"]]

    asc = client.get(
        "/tarefas",
        params={"ordenar_por": "data_atualizacao", "ordem": "asc"},
    ).json()
    assert [item["id"] for item in asc["tarefas"]] == [t2["id"], t1["id"]]


def test_consulta_periodo_apenas_data_inicio_ou_apenas_data_fim(
    client: TestClient,
    db_session: Session,
) -> None:
    datas = [
        datetime(2026, 8, 10, 9, 0, 0),
        datetime(2026, 9, 5, 14, 0, 0),
        datetime(2026, 10, 20, 18, 0, 0),
    ]
    for idx, dt in enumerate(datas, start=1):
        db_session.add(
            Tarefa(
                titulo=f"Item {idx}",
                descricao="",
                concluida=False,
                data_criacao=dt,
                data_atualizacao=dt + timedelta(seconds=10),
                tag_rel=[TarefaTag(nome="datas")],
            )
        )
    db_session.commit()

    so_inicio = client.get("/tarefas", params={"data_inicio": "2026-09-01"}).json()
    assert [item["titulo"] for item in so_inicio["tarefas"]] == ["Item 2", "Item 3"]

    so_fim = client.get("/tarefas", params={"data_fim": "2026-09-30"}).json()
    assert [item["titulo"] for item in so_fim["tarefas"]] == ["Item 1", "Item 2"]


def test_combinacao_completa_de_todos_os_query_parameters(
    client: TestClient,
    db_session: Session,
) -> None:
    registros = [
        ("Python API Alpha", False, ["python", "api"], datetime(2026, 9, 2, 10, 0, 0)),
        ("Python API Beta", False, ["python", "api"], datetime(2026, 9, 5, 10, 0, 0)),
        ("Python API Gamma", False, ["python", "api"], datetime(2026, 9, 8, 10, 0, 0)),
        ("Python API Concluida", True, ["python", "api"], datetime(2026, 9, 6, 10, 0, 0)),
        ("Python Fora Periodo", False, ["python", "api"], datetime(2026, 10, 1, 10, 0, 0)),
        ("Outra Tag", False, ["java"], datetime(2026, 9, 4, 10, 0, 0)),
    ]
    for titulo, concluida, tags, dt in registros:
        db_session.add(
            Tarefa(
                titulo=titulo,
                descricao="Teste completo",
                concluida=concluida,
                data_criacao=dt,
                data_atualizacao=dt,
                tag_rel=[TarefaTag(nome=tag) for tag in tags],
            )
        )
    db_session.commit()

    response = client.get(
        "/tarefas",
        params={
            "concluida": False,
            "tag": "python",
            "titulo": "API",
            "data_inicio": "2026-09-01",
            "data_fim": "2026-09-09",
            "ordenar_por": "data_criacao",
            "ordem": "desc",
            "pagina": 1,
            "limite": 2,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["pagina"] == 1
    assert body["limite"] == 2
    assert body["total"] == 3
    assert [item["titulo"] for item in body["tarefas"]] == [
        "Python API Gamma",
        "Python API Beta",
    ]
