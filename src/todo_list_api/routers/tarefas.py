from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Query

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


@router.post(
    "/",
    response_model=TarefaResponse,
    status_code=HTTPStatus.CREATED,
    summary="Criar uma nova tarefa",
)
def criar_tarefa(
    dados: TarefaCreate,
    db: SessionDep,
    usuario: CurrentUser,
) -> TarefaResponse:
    """Cria uma tarefa vinculada ao usuário autenticado."""
    tarefa = TarefaService.criar_tarefa(db, dados, usuario.id)
    return TarefaResponse.model_validate(tarefa)


@router.get(
    "/",
    response_model=TarefaListResponse,
    status_code=HTTPStatus.OK,
    summary="Listar tarefas com filtros, ordenação e paginação",
)
def listar_tarefas(
    db: SessionDep,
    usuario: CurrentUser,
    filtro: Annotated[FiltroTarefa, Query()],
) -> TarefaListResponse:
    """Lista tarefas do usuário autenticado com filtros combináveis, ordenação e paginação."""
    return TarefaService.listar_tarefas(db, usuario.id, filtro)


@router.get(
    "/{tarefa_id}",
    response_model=TarefaResponse,
    status_code=HTTPStatus.OK,
    summary="Consultar uma tarefa específica",
)
def obter_tarefa(
    tarefa_id: int,
    db: SessionDep,
    usuario: CurrentUser,
) -> TarefaResponse:
    """Retorna os detalhes de uma tarefa do usuário autenticado pelo seu ID."""
    tarefa = TarefaService.obter_tarefa(db, tarefa_id, usuario.id)
    return TarefaResponse.model_validate(tarefa)


@router.put(
    "/{tarefa_id}",
    response_model=TarefaResponse,
    status_code=HTTPStatus.OK,
    summary="Atualizar uma tarefa",
)
def atualizar_tarefa(
    tarefa_id: int,
    dados: TarefaUpdate,
    db: SessionDep,
    usuario: CurrentUser,
) -> TarefaResponse:
    """Atualiza todos os dados de uma tarefa do usuário autenticado."""
    tarefa = TarefaService.atualizar_tarefa(db, tarefa_id, dados, usuario.id)
    return TarefaResponse.model_validate(tarefa)


@router.patch(
    "/{tarefa_id}",
    response_model=TarefaResponse,
    status_code=HTTPStatus.OK,
    summary="Atualizar parcialmente uma tarefa",
)
def atualizar_tarefa_parcial(
    tarefa_id: int,
    dados: TarefaPatch,
    db: SessionDep,
    usuario: CurrentUser,
) -> TarefaResponse:
    """Atualiza apenas os campos informados de uma tarefa do usuário autenticado."""
    tarefa = TarefaService.atualizar_tarefa_parcial(db, tarefa_id, dados, usuario.id)
    return TarefaResponse.model_validate(tarefa)


@router.delete(
    "/{tarefa_id}",
    response_model=Mensagem,
    status_code=HTTPStatus.OK,
    summary="Excluir uma tarefa",
)
def excluir_tarefa(
    tarefa_id: int,
    db: SessionDep,
    usuario: CurrentUser,
) -> Mensagem:
    """Exclui uma tarefa do usuário autenticado pelo seu ID."""
    TarefaService.excluir_tarefa(db, tarefa_id, usuario.id)
    return Mensagem(message="Tarefa removida")
