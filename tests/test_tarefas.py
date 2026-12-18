from datetime import datetime, timedelta
from http import HTTPStatus

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from todo_list_api.models import Tarefa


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
    response = client.post("/tarefas/", json=payload)
    assert response.status_code == HTTPStatus.CREATED
    return response.json()


def test_health_check(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == HTTPStatus.OK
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
    assert ok_response.status_code == HTTPStatus.OK
    assert ok_response.json()["id"] == criada["id"]

    not_found = client.get("/tarefas/9999")
    assert not_found.status_code == HTTPStatus.NOT_FOUND


def test_atualizar_tarefa_atualiza_data_atualizacao(
    client: TestClient,
    db_session: Session,
) -> None:
    criada = _criar_tarefa(client)

    tarefa_db = db_session.get(Tarefa, criada["id"])
    assert tarefa_db is not None
    passado = tarefa_db.data_atualizacao - timedelta(minutes=5)
    tarefa_db.data_atualizacao = passado
    db_session.commit()

    payload = {
        "titulo": "Estudar FastAPI",
        "descricao": "Estudar rotas, parâmetros e respostas",
        "concluida": True,
        "tags": ["python", "fastapi"],
    }
    response = client.put(f"/tarefas/{criada['id']}", json=payload)
    assert response.status_code == HTTPStatus.OK

    atualizada = response.json()
    assert atualizada["titulo"] == "Estudar FastAPI"
    assert atualizada["descricao"] == "Estudar rotas, parâmetros e respostas"
    assert atualizada["concluida"] is True
    assert atualizada["tags"] == ["python", "fastapi"]
    assert atualizada["data_criacao"] == criada["data_criacao"]
    assert datetime.fromisoformat(atualizada["data_atualizacao"]) > passado

    not_found = client.put("/tarefas/9999", json=payload)
    assert not_found.status_code == HTTPStatus.NOT_FOUND


def test_excluir_tarefa_e_404(client: TestClient) -> None:
    criada = _criar_tarefa(client)

    delete_response = client.delete(f"/tarefas/{criada['id']}")
    assert delete_response.status_code == HTTPStatus.OK
    assert delete_response.json() == {"message": "Tarefa removida"}

    get_response = client.get(f"/tarefas/{criada['id']}")
    assert get_response.status_code == HTTPStatus.NOT_FOUND

    not_found = client.delete("/tarefas/9999")
    assert not_found.status_code == HTTPStatus.NOT_FOUND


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

    expected_two = 2

    res_concluidas = client.get("/tarefas/", params={"concluida": True}).json()
    assert res_concluidas["total"] == 1
    assert res_concluidas["tarefas"][0]["id"] == t1["id"]

    res_pendentes = client.get("/tarefas/", params={"concluida": False}).json()
    assert res_pendentes["total"] == expected_two

    res_tag = client.get("/tarefas/", params={"tag": "PYTHON"}).json()
    assert res_tag["total"] == expected_two

    res_titulo = client.get("/tarefas/", params={"titulo": "python"}).json()
    assert res_titulo["total"] == expected_two
    titulos = {item["titulo"] for item in res_titulo["tarefas"]}
    assert titulos == {"Estudar Python", "Exercícios de Python"}


def test_ordenacao_por_campos_e_direcoes(
    client: TestClient,
    db_session: Session,
) -> None:
    base_dt = datetime(2026, 9, 1, 10, 0, 0)
    itens = [
        ("Banana", base_dt),
        ("Abacaxi", base_dt + timedelta(hours=1)),
        ("Cenoura", base_dt + timedelta(hours=2)),
    ]
    ids: list[int] = []
    for titulo, dt in itens:
        tarefa = Tarefa(titulo=titulo, descricao="Ordem", tags=["frutas"])
        tarefa.data_criacao = dt
        tarefa.data_atualizacao = dt
        db_session.add(tarefa)
        db_session.flush()
        ids.append(tarefa.id)
    db_session.commit()

    res_titulo_asc = client.get(
        "/tarefas/",
        params={"ordenar_por": "titulo", "ordem": "asc"},
    ).json()
    assert [t["titulo"] for t in res_titulo_asc["tarefas"]] == ["Abacaxi", "Banana", "Cenoura"]

    res_titulo_desc = client.get(
        "/tarefas/",
        params={"ordenar_por": "titulo", "ordem": "desc"},
    ).json()
    assert [t["titulo"] for t in res_titulo_desc["tarefas"]] == ["Cenoura", "Banana", "Abacaxi"]

    res_criacao_desc = client.get(
        "/tarefas/",
        params={"ordenar_por": "data_criacao", "ordem": "desc"},
    ).json()
    assert [t["id"] for t in res_criacao_desc["tarefas"]] == [ids[2], ids[1], ids[0]]


def test_combinacao_de_filtros_e_ordenacao(
    client: TestClient,
    db_session: Session,
) -> None:
    base_dt = datetime(2026, 9, 5, 8, 0, 0)
    t1 = Tarefa(titulo="Python Básico", descricao="", concluida=False, tags=["python"])
    t1.data_criacao = base_dt
    t1.data_atualizacao = base_dt

    t2 = Tarefa(titulo="Python Avançado", descricao="", concluida=False, tags=["python"])
    t2.data_criacao = base_dt + timedelta(hours=1)
    t2.data_atualizacao = base_dt + timedelta(hours=1)

    t3 = Tarefa(titulo="Python Concluído", descricao="", concluida=True, tags=["python"])
    t3.data_criacao = base_dt + timedelta(hours=2)
    t3.data_atualizacao = base_dt + timedelta(hours=2)

    db_session.add_all([t1, t2, t3])
    db_session.commit()

    expected_total = 2
    response = client.get(
        "/tarefas/",
        params={
            "concluida": False,
            "tag": "python",
            "ordenar_por": "data_criacao",
            "ordem": "desc",
        },
    )
    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["total"] == expected_total
    assert [item["id"] for item in body["tarefas"]] == [t2.id, t1.id]


def test_paginacao(client: TestClient) -> None:
    total_esperado = 15
    pagina_esperada = 2
    limite_esperado = 5

    for indice in range(1, total_esperado + 1):
        _criar_tarefa(client, titulo=f"Tarefa {indice:02d}")

    pagina_2 = client.get(
        "/tarefas/",
        params={"pagina": pagina_esperada, "limite": limite_esperado},
    ).json()
    assert pagina_2["pagina"] == pagina_esperada
    assert pagina_2["limite"] == limite_esperado
    assert pagina_2["total"] == total_esperado
    assert len(pagina_2["tarefas"]) == limite_esperado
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
            tags=["periodo"],
        )
        tarefa.data_criacao = dt
        tarefa.data_atualizacao = dt + timedelta(minutes=1)
        db_session.add(tarefa)
    db_session.commit()

    expected_total = 2
    response = client.get(
        "/tarefas/",
        params={"data_inicio": "2026-09-01", "data_fim": "2026-09-09"},
    )
    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["total"] == expected_total
    assert [item["titulo"] for item in body["tarefas"]] == ["Tarefa 2", "Tarefa 3"]

    invalido = client.get(
        "/tarefas/",
        params={"data_inicio": "2026-09-10", "data_fim": "2026-09-01"},
    )
    assert invalido.status_code == HTTPStatus.BAD_REQUEST
