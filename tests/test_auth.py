from http import HTTPStatus

from httpx import AsyncClient

from todo_list_api.models import Usuario


async def test_obter_token_com_credenciais_validas(
    client: AsyncClient,
    usuario: Usuario,
) -> None:
    response = await client.post(
        "/auth/token",
        data={
            "username": usuario.email,
            "password": usuario.clean_password,  # type: ignore[attr-defined]
        },
    )

    assert response.status_code == HTTPStatus.OK
    body = response.json()
    assert body["token_type"] == "bearer"
    assert isinstance(body["access_token"], str)
    assert len(body["access_token"]) > 0


async def test_obter_token_com_email_inexistente_retorna_401(client: AsyncClient) -> None:
    response = await client.post(
        "/auth/token",
        data={"username": "inexistente@example.com", "password": "qualquer_senha"},
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json()["detail"] == "E-mail ou senha incorretos"
    assert response.headers["www-authenticate"] == "Bearer"


async def test_obter_token_com_senha_incorreta_retorna_401(
    client: AsyncClient,
    usuario: Usuario,
) -> None:
    response = await client.post(
        "/auth/token",
        data={"username": usuario.email, "password": "senha_errada"},
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.json()["detail"] == "E-mail ou senha incorretos"
    assert response.headers["www-authenticate"] == "Bearer"


async def test_obter_usuario_atual_autenticado_e_sem_token(
    client: AsyncClient,
    usuario: Usuario,
    token: str,
) -> None:
    sem_token = await client.get("/usuarios/me")
    assert sem_token.status_code == HTTPStatus.UNAUTHORIZED

    autenticado = await client.get(
        "/usuarios/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert autenticado.status_code == HTTPStatus.OK
    body = autenticado.json()
    assert body["id"] == usuario.id
    assert body["nome"] == usuario.nome
    assert body["email"] == usuario.email
    assert "senha_hash" not in body
