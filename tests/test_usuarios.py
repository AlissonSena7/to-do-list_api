from http import HTTPStatus

from httpx import AsyncClient

from todo_list_api.models import Usuario


async def test_criar_usuario_e_nao_expoe_senha_hash(client: AsyncClient) -> None:
    response = await client.post(
        "/usuarios/",
        json={
            "nome": "Carla Dias",
            "email": "carla@example.com",
            "senha": "senha_forte_123",
        },
    )

    assert response.status_code == HTTPStatus.CREATED
    body = response.json()
    assert isinstance(body["id"], int)
    assert body["nome"] == "Carla Dias"
    assert body["email"] == "carla@example.com"
    assert body["criado_em"] is not None
    assert body["atualizado_em"] is not None
    assert "senha_hash" not in body
    assert "senha" not in body


async def test_criar_usuario_email_duplicado_retorna_409(
    client: AsyncClient,
    usuario: Usuario,
) -> None:
    response = await client.post(
        "/usuarios/",
        json={
            "nome": "Outra Alice",
            "email": usuario.email,
            "senha": "outra_senha",
        },
    )

    assert response.status_code == HTTPStatus.CONFLICT
    assert response.json()["detail"] == "E-mail já cadastrado."


async def test_criar_usuario_nome_vazio_retorna_422(client: AsyncClient) -> None:
    response = await client.post(
        "/usuarios/",
        json={
            "nome": "   ",
            "email": "vazio@example.com",
            "senha": "123",
        },
    )

    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


async def test_listar_usuarios_sem_expor_senha_hash(
    client: AsyncClient,
    usuario: Usuario,
    outro_usuario: Usuario,
) -> None:
    expected_total = 2
    response = await client.get("/usuarios/", params={"pagina": 1, "limite": 10})

    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert len(body) == expected_total
    assert [u["email"] for u in body] == [usuario.email, outro_usuario.email]
    assert all("senha_hash" not in u for u in body)


async def test_listar_usuarios_parametro_extra_retorna_422(client: AsyncClient) -> None:
    response = await client.get("/usuarios/", params={"parametro_desconhecido": "valor"})
    assert response.status_code == HTTPStatus.UNPROCESSABLE_ENTITY


async def test_atualizar_proprio_usuario_re_hasheia_senha(
    client: AsyncClient,
    usuario: Usuario,
    token: str,
) -> None:
    response = await client.put(
        f"/usuarios/{usuario.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "nome": "Alice Atualizada",
            "email": "alice.nova@example.com",
            "senha": "nova_senha_789",
        },
    )

    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["id"] == usuario.id
    assert body["nome"] == "Alice Atualizada"
    assert body["email"] == "alice.nova@example.com"
    assert "senha_hash" not in body

    login_novo = await client.post(
        "/auth/token",
        data={"username": "alice.nova@example.com", "password": "nova_senha_789"},
    )
    assert login_novo.status_code == HTTPStatus.OK


async def test_atualizar_outro_usuario_retorna_403(
    client: AsyncClient,
    outro_usuario: Usuario,
    token: str,
) -> None:
    response = await client.put(
        f"/usuarios/{outro_usuario.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "nome": "Tentativa Inválida",
            "email": "inv@example.com",
            "senha": "123",
        },
    )

    assert response.status_code == HTTPStatus.FORBIDDEN
    assert response.json()["detail"] == "Permissão negada"


async def test_atualizar_usuario_para_email_duplicado_retorna_409(
    client: AsyncClient,
    usuario: Usuario,
    outro_usuario: Usuario,
    token: str,
) -> None:
    response = await client.put(
        f"/usuarios/{usuario.id}",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "nome": "Alice",
            "email": outro_usuario.email,
            "senha": "nova_senha_123",
        },
    )

    assert response.status_code == HTTPStatus.CONFLICT
    assert response.json()["detail"] == "E-mail já cadastrado."


async def test_excluir_proprio_usuario(
    client: AsyncClient,
    usuario: Usuario,
    token: str,
) -> None:
    response = await client.delete(
        f"/usuarios/{usuario.id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == HTTPStatus.OK
    assert response.json() == {"message": "Usuário removido"}

    me_pos_delete = await client.get(
        "/usuarios/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_pos_delete.status_code == HTTPStatus.UNAUTHORIZED


async def test_excluir_outro_usuario_retorna_403(
    client: AsyncClient,
    outro_usuario: Usuario,
    token: str,
) -> None:
    response = await client.delete(
        f"/usuarios/{outro_usuario.id}",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == HTTPStatus.FORBIDDEN
    assert response.json()["detail"] == "Permissão negada"
