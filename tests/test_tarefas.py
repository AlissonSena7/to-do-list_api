from datetime import datetime, timedelta
from http import HTTPStatus

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from tests.factories import TarefaFactory
from todo_list_api.models import Tarefa, Usuario


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _criar_tarefa(
    client: TestClient,
    token: str,
    titulo: str = "Estudar Python",
    descricao: str = "Revisar funções e classes",
    tags: list[str] | None = None,
) -> dict:
    payload = {
        "titulo": titulo,
        "descricao": descricao,
        "tags": tags if tags is not None else ["python", "estudos"],
    }
    response = client.post("/tarefas/", json=payload, headers=_auth_headers(token))
    assert response.status_code == HTTPStatus.CREATED
    return response.json()


def test_health_check(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == HTTPStatus.OK
    assert response.json()["status"] == "ok"


def test_rotas_de_tarefas_exigem_autenticacao(client: TestClient) -> None:
    assert client.post("/tarefas/", json={"titulo": "Sem auth"}).status_code == (
        HTTPStatus.UNAUTHORIZED
    )
    assert client.get("/tarefas/").status_code == HTTPStatus.UNAUTHORIZED
    assert client.get("/tarefas/1").status_code == HTTPStatus.UNAUTHORIZED
    assert (
        client.put(
            "/tarefas/1",
            json={"titulo": "X", "descricao": "", "concluida": False, "tags": []},
        ).status_code
        == HTTPStatus.UNAUTHORIZED
    )
    assert client.patch("/tarefas/1", json={"concluida": True}).status_code == (
        HTTPStatus.UNAUTHORIZED
    )
    assert client.delete("/tarefas/1").status_code == HTTPStatus.UNAUTHORIZED


def test_criar_tarefa_campos_automaticos(client: TestClient, token: str) -> None:
    dados = _criar_tarefa(
        client,
        token,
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


def test_obter_tarefa_por_id_e_404(client: TestClient, token: str) -> None:
    criada = _criar_tarefa(client, token)
    headers = _auth_headers(token)

    ok_response = client.get(f"/tarefas/{criada['id']}", headers=headers)
    assert ok_response.status_code == HTTPStatus.OK
    assert ok_response.json()["id"] == criada["id"]

    not_found = client.get("/tarefas/9999", headers=headers)
    assert not_found.status_code == HTTPStatus.NOT_FOUND


def test_atualizar_tarefa_atualiza_data_atualizacao(
    client: TestClient,
    db_session: Session,
    token: str,
) -> None:
    criada = _criar_tarefa(client, token)
    headers = _auth_headers(token)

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
    response = client.put(f"/tarefas/{criada['id']}", json=payload, headers=headers)
    assert response.status_code == HTTPStatus.OK

    atualizada = response.json()
    assert atualizada["titulo"] == "Estudar FastAPI"
    assert atualizada["descricao"] == "Estudar rotas, parâmetros e respostas"
    assert atualizada["concluida"] is True
    assert atualizada["tags"] == ["python", "fastapi"]
    assert atualizada["data_criacao"] == criada["data_criacao"]
    assert datetime.fromisoformat(atualizada["data_atualizacao"]) > passado

    not_found = client.put("/tarefas/9999", json=payload, headers=headers)
    assert not_found.status_code == HTTPStatus.NOT_FOUND


def test_patch_tarefa_atualizacao_parcial_e_nulos(
    client: TestClient,
    db_session: Session,
    token: str,
) -> None:
    criada = _criar_tarefa(
        client,
        token,
        titulo="Tarefa Original",
        descricao="Descrição Original",
        tags=["inicial"],
    )
    headers = _auth_headers(token)

    tarefa_db = db_session.get(Tarefa, criada["id"])
    assert tarefa_db is not None
    passado = tarefa_db.data_atualizacao - timedelta(minutes=5)
    tarefa_db.data_atualizacao = passado
    db_session.commit()

    res_concluida = client.patch(
        f"/tarefas/{criada['id']}",
        json={"concluida": True},
        headers=headers,
    )
    assert res_concluida.status_code == HTTPStatus.OK
    body = res_concluida.json()
    assert body["titulo"] == "Tarefa Original"
    assert body["descricao"] == "Descrição Original"
    assert body["tags"] == ["inicial"]
    assert body["concluida"] is True
    assert datetime.fromisoformat(body["data_atualizacao"]) > passado

    res_nulo = client.patch(
        f"/tarefas/{criada['id']}",
        json={"titulo": None, "tags": ["nova", " NOVA "]},
        headers=headers,
    )
    assert res_nulo.status_code == HTTPStatus.OK
    assert res_nulo.json()["titulo"] == "Tarefa Original"
    assert res_nulo.json()["tags"] == ["nova"]

    res_invalido = client.patch(
        f"/tarefas/{criada['id']}",
        json={"titulo": "   "},
        headers=headers,
    )
    assert res_invalido.status_code == HTTPStatus.UNPROCESSABLE_ENTITY

    res_not_found = client.patch("/tarefas/9999", json={"concluida": True}, headers=headers)
    assert res_not_found.status_code == HTTPStatus.NOT_FOUND


def test_excluir_tarefa_e_404(client: TestClient, token: str) -> None:
    criada = _criar_tarefa(client, token)
    headers = _auth_headers(token)

    delete_response = client.delete(f"/tarefas/{criada['id']}", headers=headers)
    assert delete_response.status_code == HTTPStatus.OK
    assert delete_response.json() == {"message": "Tarefa removida"}

    get_response = client.get(f"/tarefas/{criada['id']}", headers=headers)
    assert get_response.status_code == HTTPStatus.NOT_FOUND

    not_found = client.delete("/tarefas/9999", headers=headers)
    assert not_found.status_code == HTTPStatus.NOT_FOUND


def test_isolamento_de_tarefas_entre_usuarios(
    client: TestClient,
    token: str,
    outro_token: str,
) -> None:
    tarefa_alice = _criar_tarefa(client, token, titulo="Tarefa privada da Alice")
    tarefa_bob = _criar_tarefa(client, outro_token, titulo="Tarefa privada do Bob")

    lista_alice = client.get("/tarefas/", headers=_auth_headers(token)).json()
    assert lista_alice["total"] == 1
    assert [t["id"] for t in lista_alice["tarefas"]] == [tarefa_alice["id"]]

    lista_bob = client.get("/tarefas/", headers=_auth_headers(outro_token)).json()
    assert lista_bob["total"] == 1
    assert [t["id"] for t in lista_bob["tarefas"]] == [tarefa_bob["id"]]

    bob_headers = _auth_headers(outro_token)
    assert client.get(f"/tarefas/{tarefa_alice['id']}", headers=bob_headers).status_code == (
        HTTPStatus.NOT_FOUND
    )
    assert (
        client.put(
            f"/tarefas/{tarefa_alice['id']}",
            json={"titulo": "Hack", "descricao": "", "concluida": True, "tags": []},
            headers=bob_headers,
        ).status_code
        == HTTPStatus.NOT_FOUND
    )
    assert (
        client.patch(
            f"/tarefas/{tarefa_alice['id']}",
            json={"concluida": True},
            headers=bob_headers,
        ).status_code
        == HTTPStatus.NOT_FOUND
    )
    assert client.delete(f"/tarefas/{tarefa_alice['id']}", headers=bob_headers).status_code == (
        HTTPStatus.NOT_FOUND
    )


def test_filtros_individuais_concluida_tag_e_titulo(client: TestClient, token: str) -> None:
    headers = _auth_headers(token)
    t1 = _criar_tarefa(client, token, titulo="Estudar Python", tags=["python", "estudos"])
    _criar_tarefa(client, token, titulo="Exercícios de Python", tags=["python"])
    _criar_tarefa(client, token, titulo="Comprar café", tags=["casa"])

    client.patch(f"/tarefas/{t1['id']}", json={"concluida": True}, headers=headers)

    expected_two = 2

    res_concluidas = client.get("/tarefas/", params={"concluida": True}, headers=headers).json()
    assert res_concluidas["total"] == 1
    assert res_concluidas["tarefas"][0]["id"] == t1["id"]

    res_pendentes = client.get("/tarefas/", params={"concluida": False}, headers=headers).json()
    assert res_pendentes["total"] == expected_two

    res_tag = client.get("/tarefas/", params={"tag": "PYTHON"}, headers=headers).json()
    assert res_tag["total"] == expected_two

    res_titulo = client.get("/tarefas/", params={"titulo": "python"}, headers=headers).json()
    assert res_titulo["total"] == expected_two
    titulos = {item["titulo"] for item in res_titulo["tarefas"]}
    assert titulos == {"Estudar Python", "Exercícios de Python"}


def test_ordenacao_por_campos_e_direcoes(
    client: TestClient,
    db_session: Session,
    usuario: Usuario,
    token: str,
) -> None:
    headers = _auth_headers(token)
    base_dt = datetime(2026, 9, 1, 10, 0, 0)
    itens = [
        ("Banana", base_dt),
        ("Abacaxi", base_dt + timedelta(hours=1)),
        ("Cenoura", base_dt + timedelta(hours=2)),
    ]
    ids: list[int] = []
    for titulo, dt in itens:
        tarefa = Tarefa(titulo=titulo, descricao="Ordem", usuario_id=usuario.id, tags=["frutas"])
        tarefa.data_criacao = dt
        tarefa.data_atualizacao = dt
        db_session.add(tarefa)
        db_session.flush()
        ids.append(tarefa.id)
    db_session.commit()

    res_titulo_asc = client.get(
        "/tarefas/",
        params={"ordenar_por": "titulo", "ordem": "asc"},
        headers=headers,
    ).json()
    assert [t["titulo"] for t in res_titulo_asc["tarefas"]] == ["Abacaxi", "Banana", "Cenoura"]

    res_titulo_desc = client.get(
        "/tarefas/",
        params={"ordenar_por": "titulo", "ordem": "desc"},
        headers=headers,
    ).json()
    assert [t["titulo"] for t in res_titulo_desc["tarefas"]] == ["Cenoura", "Banana", "Abacaxi"]

    res_criacao_desc = client.get(
        "/tarefas/",
        params={"ordenar_por": "data_criacao", "ordem": "desc"},
        headers=headers,
    ).json()
    assert [t["id"] for t in res_criacao_desc["tarefas"]] == [ids[2], ids[1], ids[0]]


def test_combinacao_de_filtros_e_ordenacao(
    client: TestClient,
    db_session: Session,
    usuario: Usuario,
    token: str,
) -> None:
    headers = _auth_headers(token)
    base_dt = datetime(2026, 9, 5, 8, 0, 0)
    t1 = Tarefa(
        titulo="Python Básico",
        descricao="",
        usuario_id=usuario.id,
        concluida=False,
        tags=["python"],
    )
    t1.data_criacao = base_dt
    t1.data_atualizacao = base_dt

    t2 = Tarefa(
        titulo="Python Avançado",
        descricao="",
        usuario_id=usuario.id,
        concluida=False,
        tags=["python"],
    )
    t2.data_criacao = base_dt + timedelta(hours=1)
    t2.data_atualizacao = base_dt + timedelta(hours=1)

    t3 = Tarefa(
        titulo="Python Concluído",
        descricao="",
        usuario_id=usuario.id,
        concluida=True,
        tags=["python"],
    )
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
        headers=headers,
    )
    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["total"] == expected_total
    assert [item["id"] for item in body["tarefas"]] == [t2.id, t1.id]


def test_paginacao_com_factory_boy(
    client: TestClient,
    session: Session,
    usuario: Usuario,
    token: str,
) -> None:
    total_esperado = 15
    pagina_esperada = 2
    limite_esperado = 5

    TarefaFactory.reset_sequence(0)
    tarefas = TarefaFactory.create_batch(
        total_esperado,
        usuario_id=usuario.id,
        concluida=False,
    )
    session.add_all(tarefas)
    session.commit()

    pagina_2 = client.get(
        "/tarefas/",
        params={"pagina": pagina_esperada, "limite": limite_esperado},
        headers=_auth_headers(token),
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
    usuario: Usuario,
    token: str,
) -> None:
    headers = _auth_headers(token)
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
            usuario_id=usuario.id,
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
        headers=headers,
    )
    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["total"] == expected_total
    assert [item["titulo"] for item in body["tarefas"]] == ["Tarefa 2", "Tarefa 3"]

    invalido = client.get(
        "/tarefas/",
        params={"data_inicio": "2026-09-10", "data_fim": "2026-09-01"},
        headers=headers,
    )
    assert invalido.status_code == HTTPStatus.BAD_REQUEST
