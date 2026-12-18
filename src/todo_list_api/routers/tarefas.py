from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Query

from todo_list_api.db.session import SessionDep
from todo_list_api.schemas.tarefa import (
    FiltroTarefa,
    Mensagem,
    TarefaCreate,
    TarefaListResponse,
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
def criar_tarefa(dados: TarefaCreate, db: SessionDep) -> TarefaResponse:
    """Cria uma tarefa com `id`, `concluida=false`, `data_criacao` e `data_atualizacao`."""
    tarefa = TarefaService.criar_tarefa(db, dados)
    return TarefaResponse.model_validate(tarefa)


@router.get(
    "/",
    response_model=TarefaListResponse,
    status_code=HTTPStatus.OK,
    summary="Listar tarefas com filtros, ordenação e paginação",
)
def listar_tarefas(
    db: SessionDep,
    filtro: Annotated[FiltroTarefa, Query()],
) -> TarefaListResponse:
    """Lista tarefas com suporte a filtros combináveis, ordenação, paginação e período."""
    return TarefaService.listar_tarefas(db, filtro)


@router.get(
    "/{tarefa_id}",
    response_model=TarefaResponse,
    status_code=HTTPStatus.OK,
    summary="Consultar uma tarefa específica",
)
def obter_tarefa(tarefa_id: int, db: SessionDep) -> TarefaResponse:
    """Retorna os detalhes de uma tarefa pelo seu ID."""
    tarefa = TarefaService.obter_tarefa(db, tarefa_id)
    return TarefaResponse.model_validate(tarefa)


@router.put(
    "/{tarefa_id}",
    response_model=TarefaResponse,
    status_code=HTTPStatus.OK,
    summary="Atualizar uma tarefa",
)
def atualizar_tarefa(tarefa_id: int, dados: TarefaUpdate, db: SessionDep) -> TarefaResponse:
    """Atualiza os dados de uma tarefa e renova `data_atualizacao` automaticamente."""
    tarefa = TarefaService.atualizar_tarefa(db, tarefa_id, dados)
    return TarefaResponse.model_validate(tarefa)


@router.delete(
    "/{tarefa_id}",
    response_model=Mensagem,
    status_code=HTTPStatus.OK,
    summary="Excluir uma tarefa",
)
def excluir_tarefa(tarefa_id: int, db: SessionDep) -> Mensagem:
    """Exclui uma tarefa pelo seu ID."""
    TarefaService.excluir_tarefa(db, tarefa_id)
    return Mensagem(message="Tarefa removida")
