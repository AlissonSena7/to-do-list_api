from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Path, Query

from todo_list_api.auth import CurrentUser
from todo_list_api.db.session import SessionDep
from todo_list_api.schemas.tarefa import (
    FiltroTarefa,
    Mensagem,
    TarefaCreate,
    TarefaListResponse,
    TarefaPatch,
    TarefaResponse,
    TarefaUpdate,
)
from todo_list_api.services.tarefa_service import TarefaService

router = APIRouter(prefix="/tarefas", tags=["tarefas"])

type TarefaIdPath = Annotated[int, Path(ge=1, description="Identificador único da tarefa")]


@router.post(
    "/",
    response_model=TarefaResponse,
    status_code=HTTPStatus.CREATED,
    summary="Criar uma nova tarefa",
)
async def criar_tarefa(
    dados: TarefaCreate,
    db: SessionDep,
    usuario: CurrentUser,
) -> TarefaResponse:
    """Cria uma tarefa vinculada ao usuário autenticado."""
    tarefa = await TarefaService.criar_tarefa(db, dados, usuario.id)
    return TarefaResponse.model_validate(tarefa)


@router.get(
    "/",
    response_model=TarefaListResponse,
    status_code=HTTPStatus.OK,
    summary="Listar tarefas com filtros, ordenação e paginação",
)
async def listar_tarefas(
    db: SessionDep,
    usuario: CurrentUser,
    filtro: Annotated[FiltroTarefa, Query()],
) -> TarefaListResponse:
    """Lista tarefas do usuário autenticado com filtros combináveis, ordenação e paginação."""
    return await TarefaService.listar_tarefas(db, usuario.id, filtro)


@router.get(
    "/{tarefa_id}",
    response_model=TarefaResponse,
    status_code=HTTPStatus.OK,
    summary="Consultar uma tarefa específica",
)
async def obter_tarefa(
    tarefa_id: TarefaIdPath,
    db: SessionDep,
    usuario: CurrentUser,
) -> TarefaResponse:
    """Retorna os detalhes de uma tarefa do usuário autenticado pelo seu ID."""
    tarefa = await TarefaService.obter_tarefa(db, tarefa_id, usuario.id)
    return TarefaResponse.model_validate(tarefa)


@router.put(
    "/{tarefa_id}",
    response_model=TarefaResponse,
    status_code=HTTPStatus.OK,
    summary="Atualizar uma tarefa",
)
async def atualizar_tarefa(
    tarefa_id: TarefaIdPath,
    dados: TarefaUpdate,
    db: SessionDep,
    usuario: CurrentUser,
) -> TarefaResponse:
    """Atualiza todos os dados de uma tarefa do usuário autenticado."""
    tarefa = await TarefaService.atualizar_tarefa(db, tarefa_id, dados, usuario.id)
    return TarefaResponse.model_validate(tarefa)


@router.patch(
    "/{tarefa_id}",
    response_model=TarefaResponse,
    status_code=HTTPStatus.OK,
    summary="Atualizar parcialmente uma tarefa",
)
async def atualizar_tarefa_parcial(
    tarefa_id: TarefaIdPath,
    dados: TarefaPatch,
    db: SessionDep,
    usuario: CurrentUser,
) -> TarefaResponse:
    """Atualiza apenas os campos informados de uma tarefa do usuário autenticado."""
    tarefa = await TarefaService.atualizar_tarefa_parcial(db, tarefa_id, dados, usuario.id)
    return TarefaResponse.model_validate(tarefa)


@router.delete(
    "/{tarefa_id}",
    response_model=Mensagem,
    status_code=HTTPStatus.OK,
    summary="Excluir uma tarefa",
)
async def excluir_tarefa(
    tarefa_id: TarefaIdPath,
    db: SessionDep,
    usuario: CurrentUser,
) -> Mensagem:
    """Exclui uma tarefa do usuário autenticado pelo seu ID."""
    await TarefaService.excluir_tarefa(db, tarefa_id, usuario.id)
    return Mensagem(message="Tarefa removida")
