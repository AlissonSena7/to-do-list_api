from datetime import UTC, datetime, timedelta
from http import HTTPStatus
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select

from todo_list_api.core.config import settings
from todo_list_api.db.session import SessionDep
from todo_list_api.models.usuario import Usuario

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


def create_access_token(data: dict) -> str:
    """Gera um token JWT assinado com expiração em UTC."""
    to_encode = data.copy()
    if "sub" in to_encode and to_encode["sub"] is not None:
        to_encode["sub"] = str(to_encode["sub"])
    expire = datetime.now(UTC) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


async def get_current_user(
    db: SessionDep,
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
        usuario = await db.scalar(select(Usuario).where(Usuario.id == int(subject)))
    else:
        usuario = await db.scalar(select(Usuario).where(Usuario.email == subject))

    if usuario is None:
        raise credentials_exception

    return usuario


type CurrentUser = Annotated[Usuario, Depends(get_current_user)]
