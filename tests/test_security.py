from http import HTTPStatus

import jwt
from fastapi.testclient import TestClient

from todo_list_api.auth import create_access_token
from todo_list_api.core.config import settings
from todo_list_api.models import Usuario
from todo_list_api.security import get_password_hash, verify_password


def test_hash_e_verificacao_de_senha() -> None:
    senha = "minha-senha-super-secreta"
    senha_hash = get_password_hash(senha)

    assert senha_hash != senha
    assert senha_hash.startswith("$argon2")
    assert verify_password(senha, senha_hash) is True
    assert verify_password("senha-errada", senha_hash) is False


def test_create_access_token_payload_e_expiracao() -> None:
    token = create_access_token({"sub": "alice@example.com"})
    decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

    assert decoded["sub"] == "alice@example.com"
    assert "exp" in decoded


def test_create_access_token_converte_sub_numerico_para_string() -> None:
    token = create_access_token({"sub": 42})
    decoded = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

    assert decoded["sub"] == "42"


def test_token_invalido_retorna_401(client: TestClient) -> None:
    response = client.get(
        "/usuarios/me",
        headers={"Authorization": "Bearer token-invalido"},
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED
    assert response.headers["www-authenticate"] == "Bearer"


def test_token_sem_sub_retorna_401(client: TestClient) -> None:
    token_sem_sub = create_access_token({"role": "user"})
    response = client.get(
        "/usuarios/me",
        headers={"Authorization": f"Bearer {token_sem_sub}"},
    )

    assert response.status_code == HTTPStatus.UNAUTHORIZED


def test_token_com_usuario_inexistente_retorna_401(client: TestClient) -> None:
    token_email = create_access_token({"sub": "naoexiste@example.com"})
    res_email = client.get(
        "/usuarios/me",
        headers={"Authorization": f"Bearer {token_email}"},
    )
    assert res_email.status_code == HTTPStatus.UNAUTHORIZED

    token_id = create_access_token({"sub": 9999})
    res_id = client.get(
        "/usuarios/me",
        headers={"Authorization": f"Bearer {token_id}"},
    )
    assert res_id.status_code == HTTPStatus.UNAUTHORIZED


def test_token_com_sub_id_numerico_autentica_usuario(
    client: TestClient,
    usuario: Usuario,
) -> None:
    token_id = create_access_token({"sub": usuario.id})
    response = client.get(
        "/usuarios/me",
        headers={"Authorization": f"Bearer {token_id}"},
    )

    assert response.status_code == HTTPStatus.OK
    assert response.json()["id"] == usuario.id
    assert response.json()["email"] == usuario.email


def test_openapi_token_url_configurado(client: TestClient) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == HTTPStatus.OK

    schema = response.json()
    security_schemes = schema["components"]["securitySchemes"]
    token_url = security_schemes["OAuth2PasswordBearer"]["flows"]["password"]["tokenUrl"]
    assert token_url == "auth/token"
