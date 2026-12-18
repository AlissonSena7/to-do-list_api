from datetime import UTC, datetime
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from todo_list_api.db.session import get_db
from todo_list_api.models.usuario import Usuario
from todo_list_api.schemas.tarefa import Mensagem
from todo_list_api.schemas.usuario import UsuarioCreate, UsuarioResponse, UsuarioUpdate
from todo_list_api.security import get_current_user, get_password_hash

router = APIRouter(prefix="/usuarios", tags=["Usuários"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[Usuario, Depends(get_current_user)]


@router.post(
    "",
    response_model=UsuarioResponse,
    status_code=HTTPStatus.CREATED,
    summary="Cadastrar um novo usuário",
)
def criar_usuario(dados: UsuarioCreate, db: DbSession) -> UsuarioResponse:
    """Cadastra um novo usuário com senha criptografada em Argon2."""
    existente = db.scalar(select(Usuario).where(Usuario.email == dados.email))
    if existente is not None:
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT,
            detail="E-mail já cadastrado.",
        )

    usuario = Usuario(
        nome=dados.nome,
        email=dados.email,
        senha_hash=get_password_hash(dados.senha),
    )
    db.add(usuario)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT,
            detail="E-mail já cadastrado.",
        ) from exc

    db.refresh(usuario)
    return UsuarioResponse.model_validate(usuario)


@router.get(
    "",
    response_model=list[UsuarioResponse],
    status_code=HTTPStatus.OK,
    summary="Listar usuários cadastrados",
)
def listar_usuarios(
    db: DbSession,
    skip: Annotated[int, Query(ge=0, description="Quantidade de registros a pular")] = 0,
    limit: Annotated[int, Query(ge=1, le=100, description="Quantidade máxima de registros")] = 100,
) -> list[UsuarioResponse]:
    """Retorna a lista de usuários cadastrados sem expor `senha_hash`."""
    stmt = select(Usuario).order_by(Usuario.id.asc()).offset(skip).limit(limit)
    usuarios = list(db.scalars(stmt).all())
    return [UsuarioResponse.model_validate(u) for u in usuarios]


@router.get(
    "/me",
    response_model=UsuarioResponse,
    status_code=HTTPStatus.OK,
    summary="Consultar dados do usuário autenticado",
)
def obter_usuario_atual(usuario_atual: CurrentUser) -> UsuarioResponse:
    """Retorna os dados do usuário autenticado pelo token JWT."""
    return UsuarioResponse.model_validate(usuario_atual)


@router.put(
    "/{usuario_id}",
    response_model=UsuarioResponse,
    status_code=HTTPStatus.OK,
    summary="Atualizar dados do usuário autenticado",
)
def atualizar_usuario(
    usuario_id: int,
    dados: UsuarioUpdate,
    db: DbSession,
    usuario_atual: CurrentUser,
) -> UsuarioResponse:
    """Atualiza os dados do próprio usuário autenticado, re-hasheando a senha."""
    if usuario_atual.id != usuario_id:
        raise HTTPException(
            status_code=HTTPStatus.FORBIDDEN,
            detail="Permissão negada",
        )

    if dados.email != usuario_atual.email:
        existente = db.scalar(select(Usuario).where(Usuario.email == dados.email))
        if existente is not None:
            raise HTTPException(
                status_code=HTTPStatus.CONFLICT,
                detail="E-mail já cadastrado.",
            )

    usuario_atual.nome = dados.nome
    usuario_atual.email = dados.email
    usuario_atual.senha_hash = get_password_hash(dados.senha)
    usuario_atual.atualizado_em = datetime.now(UTC)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT,
            detail="E-mail já cadastrado.",
        ) from exc

    db.refresh(usuario_atual)
    return UsuarioResponse.model_validate(usuario_atual)


@router.delete(
    "/{usuario_id}",
    response_model=Mensagem,
    status_code=HTTPStatus.OK,
    summary="Excluir o usuário autenticado",
)
def excluir_usuario(
    usuario_id: int,
    db: DbSession,
    usuario_atual: CurrentUser,
) -> Mensagem:
    """Remove o próprio usuário autenticado do banco de dados."""
    if usuario_atual.id != usuario_id:
        raise HTTPException(
            status_code=HTTPStatus.FORBIDDEN,
            detail="Permissão negada",
        )

    db.delete(usuario_atual)
    db.commit()
    return Mensagem(message="Usuário removido")
