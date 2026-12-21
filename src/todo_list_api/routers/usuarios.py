from datetime import UTC, datetime
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from todo_list_api.auth import CurrentUser
from todo_list_api.db.session import SessionDep
from todo_list_api.models.usuario import Usuario
from todo_list_api.schemas.tarefa import FiltroPagina, Mensagem
from todo_list_api.schemas.usuario import UsuarioCreate, UsuarioResponse, UsuarioUpdate
from todo_list_api.security import get_password_hash

router = APIRouter(prefix="/usuarios", tags=["usuarios"])

type UsuarioIdPath = Annotated[int, Path(ge=1, description="Identificador único do usuário")]


@router.post(
    "/",
    response_model=UsuarioResponse,
    status_code=HTTPStatus.CREATED,
    summary="Cadastrar um novo usuário",
)
async def criar_usuario(dados: UsuarioCreate, db: SessionDep) -> UsuarioResponse:
    """Cadastra um novo usuário com senha criptografada em Argon2."""
    existente = await db.scalar(select(Usuario).where(Usuario.email == dados.email))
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
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT,
            detail="E-mail já cadastrado.",
        ) from exc

    await db.refresh(usuario)
    return UsuarioResponse.model_validate(usuario)


@router.get(
    "/",
    response_model=list[UsuarioResponse],
    status_code=HTTPStatus.OK,
    summary="Listar usuários cadastrados",
)
async def listar_usuarios(
    db: SessionDep,
    filtro: Annotated[FiltroPagina, Query()],
) -> list[UsuarioResponse]:
    """Retorna a lista paginada de usuários cadastrados sem expor `senha_hash`."""
    offset = (filtro.pagina - 1) * filtro.limite
    stmt = select(Usuario).order_by(Usuario.id.asc()).offset(offset).limit(filtro.limite)
    usuarios = list((await db.scalars(stmt)).all())
    return [UsuarioResponse.model_validate(u) for u in usuarios]


@router.get(
    "/me",
    response_model=UsuarioResponse,
    status_code=HTTPStatus.OK,
    summary="Consultar dados do usuário autenticado",
)
async def obter_usuario_atual(usuario_atual: CurrentUser) -> UsuarioResponse:
    """Retorna os dados do usuário autenticado pelo token JWT."""
    return UsuarioResponse.model_validate(usuario_atual)


@router.put(
    "/{usuario_id}",
    response_model=UsuarioResponse,
    status_code=HTTPStatus.OK,
    summary="Atualizar dados do usuário autenticado",
)
async def atualizar_usuario(
    usuario_id: UsuarioIdPath,
    dados: UsuarioUpdate,
    db: SessionDep,
    usuario_atual: CurrentUser,
) -> UsuarioResponse:
    """Atualiza os dados do próprio usuário autenticado, re-hasheando a senha."""
    if usuario_atual.id != usuario_id:
        raise HTTPException(
            status_code=HTTPStatus.FORBIDDEN,
            detail="Permissão negada",
        )

    if dados.email != usuario_atual.email:
        existente = await db.scalar(select(Usuario).where(Usuario.email == dados.email))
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
        await db.commit()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(
            status_code=HTTPStatus.CONFLICT,
            detail="E-mail já cadastrado.",
        ) from exc

    await db.refresh(usuario_atual)
    return UsuarioResponse.model_validate(usuario_atual)


@router.delete(
    "/{usuario_id}",
    response_model=Mensagem,
    status_code=HTTPStatus.OK,
    summary="Excluir o usuário autenticado",
)
async def excluir_usuario(
    usuario_id: UsuarioIdPath,
    db: SessionDep,
    usuario_atual: CurrentUser,
) -> Mensagem:
    """Remove o próprio usuário autenticado do banco de dados."""
    if usuario_atual.id != usuario_id:
        raise HTTPException(
            status_code=HTTPStatus.FORBIDDEN,
            detail="Permissão negada",
        )

    await db.delete(usuario_atual)
    await db.commit()
    return Mensagem(message="Usuário removido")
