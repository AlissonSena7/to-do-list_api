from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from todo_list_api.db.session import get_db
from todo_list_api.models.usuario import Usuario
from todo_list_api.schemas.usuario import Token
from todo_list_api.security import create_access_token, verify_password

router = APIRouter(tags=["Autenticação"])

DbSession = Annotated[Session, Depends(get_db)]
OAuth2Form = Annotated[OAuth2PasswordRequestForm, Depends()]


@router.post(
    "/token",
    response_model=Token,
    status_code=HTTPStatus.OK,
    summary="Autenticar usuário e obter token JWT",
)
def login_for_access_token(form_data: OAuth2Form, db: DbSession) -> Token:
    """Autentica via OAuth2 Password Flow (`username` = e-mail) e retorna JWT Bearer."""
    usuario = db.scalar(select(Usuario).where(Usuario.email == form_data.username))

    if usuario is None or not verify_password(form_data.password, usuario.senha_hash):
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail="E-mail ou senha incorretos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"sub": usuario.email})
    return Token(access_token=access_token, token_type="bearer")
