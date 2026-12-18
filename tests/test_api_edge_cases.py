from datetime import datetime, timedelta
from http import HTTPStatus

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from todo_list_api.models import Tarefa, Usuario
from todo_list_api.repositories.tarefa_repository import TarefaRepository


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_criar_tarefa_apenas_com_titulo_usa_defaults(client: TestClient, token: str) -> None:
    response = client.post(
        "/tarefas/",
        json={"titulo": "Ler documentação"},
        headers=_auth_headers(token),
    )
    assert response.status_code == HTTPStatus.CREATED

    body = response.json()
    assert body["titulo"] == "Ler documentação"
    assert not body["descricao"]
    assert body["tags"] == []
    assert body["concluida"] is False


def test_criar_tarefa_titulo_ou_tag_invalida_retorna_422(client: TestClient, token: str) -> None:
    headers = _auth_headers(token)

    sem_titulo = client.post("/tarefas/", json={"descricao": "Sem título"}, headers=headers)
    assert sem_titulo.status_code == HTTPStatus.UNPROCESSABLE_ENTITY

    titulo_vazio = client.post("/tarefas/", json={"titulo": ""}, headers=headers)
    assert titulo_vazio.status_code == HTTPStatus.UNPROCESSABLE_ENTITY

    titulo_espacos = client.post("/tarefas/", json={"titulo": "   "}, headers=headers)
    assert titulo_espacos.status_code == HTTPStatus.UNPROCESSABLE_ENTITY

    titulo_longo = client.post("/tarefas/", json={"titulo": "a" * 101}, headers=headers)
    assert titulo_longo.status_code == HTTPStatus.UNPROCESSABLE_ENTITY

    tag_longa = client.post("/tarefas/", json={"titulo": "Ok", "tags": ["t" * 31]}, headers=headers)
    assert tag_longa.status_code == HTTPStatus.UNPROCESSABLE_ENTITY

    descricao_longa = client.post(
        "/tarefas/",
        json={"titulo": "Ok", "descricao": "d" * 501},
        headers=headers,
    )
    assert descricao_longa.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


def test_erro_de_integridade_no_commit_retorna_400_com_rollback(
    session: Session,
    usuario: Usuario,
) -> None:
    tarefa_invalida = Tarefa(
        titulo="   ",
        descricao="Violação de CheckConstraint",
        usuario_id=usuario.id,
    )
    session.add(tarefa_invalida)

    with pytest.raises(HTTPException) as exc_info:
        TarefaRepository._commit(session)

    assert exc_info.value.status_code == HTTPStatus.BAD_REQUEST
    assert exc_info.value.detail == "Erro de integridade ao salvar tarefa."
    assert session.in_transaction() is False


def test_parametros_paginacao_e_ordenacao_invalidos_retornam_422(
    client: TestClient,
    token: str,
) -> None:
    headers = _auth_headers(token)
    assert (
        client.get("/tarefas/", params={"pagina": 0}, headers=headers).status_code
        == HTTPStatus.UNPROCESSABLE_ENTITY
    )
    assert (
        client.get("/tarefas/", params={"limite": 0}, headers=headers).status_code
        == HTTPStatus.UNPROCESSABLE_ENTITY
    )
    assert (
        client.get("/tarefas/", params={"limite": 101}, headers=headers).status_code
        == HTTPStatus.UNPROCESSABLE_ENTITY
    )
    assert (
        client.get("/tarefas/", params={"ordenar_por": "invalido"}, headers=headers).status_code
        == HTTPStatus.UNPROCESSABLE_ENTITY
    )
    assert (
        client.get("/tarefas/", params={"ordem": "aleatorio"}, headers=headers).status_code
        == HTTPStatus.UNPROCESSABLE_ENTITY
    )
    assert (
        client.get(
            "/tarefas/",
            params={"campo_desconhecido": "valor"},
            headers=headers,
        ).status_code
        == HTTPStatus.UNPROCESSABLE_ENTITY
    )


def test_atualizar_tarefa_limpando_tags(client: TestClient, token: str) -> None:
    headers = _auth_headers(token)
    criada = client.post(
        "/tarefas/",
        json={"titulo": "Com tags", "descricao": "Desc", "tags": ["a", "b"]},
        headers=headers,
    ).json()

    response = client.put(
        f"/tarefas/{criada['id']}",
        json={
            "titulo": "Sem tags",
            "descricao": "Atualizada",
            "concluida": True,
            "tags": [],
        },
        headers=headers,
    )
    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["tags"] == []
    assert body["concluida"] is True

    por_tag_antiga = client.get("/tarefas/", params={"tag": "a"}, headers=headers).json()
    assert por_tag_antiga["total"] == 0


def test_ordenacao_por_data_atualizacao(
    client: TestClient,
    db_session: Session,
    token: str,
) -> None:
    headers = _auth_headers(token)
    t1 = client.post("/tarefas/", json={"titulo": "Primeira"}, headers=headers).json()
    t2 = client.post("/tarefas/", json={"titulo": "Segunda"}, headers=headers).json()

    reg1 = db_session.get(Tarefa, t1["id"])
    reg2 = db_session.get(Tarefa, t2["id"])
    assert reg1 is not None
    assert reg2 is not None
    reg1.data_atualizacao = datetime(2026, 9, 1, 8, 0, 0)
    reg2.data_atualizacao = datetime(2026, 9, 1, 9, 0, 0)
    db_session.commit()

    client.put(
        f"/tarefas/{t1['id']}",
        json={
            "titulo": "Primeira atualizada",
            "descricao": "",
            "concluida": False,
            "tags": [],
        },
        headers=headers,
    )

    desc = client.get(
        "/tarefas/",
        params={"ordenar_por": "data_atualizacao", "ordem": "desc"},
        headers=headers,
    ).json()
    assert [item["id"] for item in desc["tarefas"]] == [t1["id"], t2["id"]]

    asc = client.get(
        "/tarefas/",
        params={"ordenar_por": "data_atualizacao", "ordem": "asc"},
        headers=headers,
    ).json()
    assert [item["id"] for item in asc["tarefas"]] == [t2["id"], t1["id"]]


def test_consulta_periodo_apenas_data_inicio_ou_apenas_data_fim(
    client: TestClient,
    db_session: Session,
    usuario: Usuario,
    token: str,
) -> None:
    headers = _auth_headers(token)
    datas = [
        datetime(2026, 8, 10, 9, 0, 0),
        datetime(2026, 9, 5, 14, 0, 0),
        datetime(2026, 10, 20, 18, 0, 0),
    ]
    for idx, dt in enumerate(datas, start=1):
        tarefa = Tarefa(
            titulo=f"Item {idx}",
            descricao="",
            usuario_id=usuario.id,
            concluida=False,
            tags=["datas"],
        )
        tarefa.data_criacao = dt
        tarefa.data_atualizacao = dt + timedelta(seconds=10)
        db_session.add(tarefa)
    db_session.commit()

    so_inicio = client.get(
        "/tarefas/",
        params={"data_inicio": "2026-09-01"},
        headers=headers,
    ).json()
    assert [item["titulo"] for item in so_inicio["tarefas"]] == ["Item 2", "Item 3"]

    so_fim = client.get("/tarefas/", params={"data_fim": "2026-09-30"}, headers=headers).json()
    assert [item["titulo"] for item in so_fim["tarefas"]] == ["Item 1", "Item 2"]


def test_combinacao_completa_de_todos_os_query_parameters(
    client: TestClient,
    db_session: Session,
    usuario: Usuario,
    token: str,
) -> None:
    headers = _auth_headers(token)
    registros = [
        ("Python API Alpha", False, ["python", "api"], datetime(2026, 9, 2, 10, 0, 0)),
        ("Python API Beta", False, ["python", "api"], datetime(2026, 9, 5, 10, 0, 0)),
        ("Python API Gamma", False, ["python", "api"], datetime(2026, 9, 8, 10, 0, 0)),
        ("Python API Concluida", True, ["python", "api"], datetime(2026, 9, 6, 10, 0, 0)),
        ("Python Fora Periodo", False, ["python", "api"], datetime(2026, 10, 1, 10, 0, 0)),
        ("Outra Tag", False, ["java"], datetime(2026, 9, 4, 10, 0, 0)),
    ]
    for titulo, concluida, tags, dt in registros:
        tarefa = Tarefa(
            titulo=titulo,
            descricao="Teste completo",
            usuario_id=usuario.id,
            concluida=concluida,
            tags=tags,
        )
        tarefa.data_criacao = dt
        tarefa.data_atualizacao = dt
        db_session.add(tarefa)
    db_session.commit()

    limite_esperado = 2
    total_esperado = 3
    response = client.get(
        "/tarefas/",
        params={
            "concluida": False,
            "tag": "python",
            "titulo": "API",
            "data_inicio": "2026-09-01",
            "data_fim": "2026-09-09",
            "ordenar_por": "data_criacao",
            "ordem": "desc",
            "pagina": 1,
            "limite": limite_esperado,
        },
        headers=headers,
    )
    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["pagina"] == 1
    assert body["limite"] == limite_esperado
    assert body["total"] == total_esperado
    assert [item["titulo"] for item in body["tarefas"]] == [
        "Python API Gamma",
        "Python API Beta",
    ]
