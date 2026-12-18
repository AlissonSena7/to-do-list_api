from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from todo_list_api.core.config import settings
from todo_list_api.db.session import get_db
from todo_list_api.models.usuario import Usuario

pwd_context = PasswordHash.recommended()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def get_password_hash(senha: str) -> str:
    """Gera o hash Argon2 seguro de uma senha em texto puro."""
    return pwd_context.hash(senha)


def verify_password(senha: str, senha_hash: str) -> bool:
    """Verifica se a senha em texto puro corresponde ao hash armazenado."""
    return pwd_context.verify(senha, senha_hash)


def create_access_token(data: dict) -> str:
    """Gera um token JWT assinado com expiração em UTC."""
    to_encode = data.copy()
    if "sub" in to_encode and to_encode["sub"] is not None:
        to_encode["sub"] = str(to_encode["sub"])
    expire = datetime.now(UTC) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def get_current_user(
    db: Annotated[Session, Depends(get_db)],
    token: Annotated[str, Depends(oauth2_scheme)],
) -> Usuario:
    """Valida o token JWT Bearer e retorna o usuário autenticado do banco."""
    credentials_exception = HTTPException(
        status_code=HTTPStatus.UNAUTHORIZED,
        detail="Não foi possível validar as credenciais",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        subject: str | None = payload.get("sub")
        if not subject:
            raise credentials_exception
    except jwt.InvalidTokenError as exc:
        raise credentials_exception from exc

    if subject.isdigit():
        usuario = db.scalar(select(Usuario).where(Usuario.id == int(subject)))
    else:
        usuario = db.scalar(select(Usuario).where(Usuario.email == subject))

    if usuario is None:
        raise credentials_exception

    return usuario
