from datetime import date
from http import HTTPStatus
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from todo_list_api.db.session import get_db
from todo_list_api.schemas.tarefa import (
    Mensagem,
    Ordem,
    OrdenarPor,
    TarefaCreate,
    TarefaListResponse,
    TarefaResponse,
    TarefaUpdate,
)
from todo_list_api.services.tarefa_service import TarefaService

router = APIRouter(prefix="/tarefas", tags=["Tarefas"])

DbSession = Annotated[Session, Depends(get_db)]


@router.post(
    "",
    response_model=TarefaResponse,
    status_code=HTTPStatus.CREATED,
    summary="Criar uma nova tarefa",
)
def criar_tarefa(dados: TarefaCreate, db: DbSession) -> TarefaResponse:
    """Cria uma tarefa com `id`, `concluida=false`, `data_criacao` e `data_atualizacao`."""
    tarefa = TarefaService.criar_tarefa(db, dados)
    return TarefaResponse.model_validate(tarefa)


@router.get(
    "",
    response_model=TarefaListResponse,
    status_code=HTTPStatus.OK,
    summary="Listar tarefas com filtros, ordenação e paginação",
)
def listar_tarefas(
    db: DbSession,
    concluida: Annotated[bool | None, Query(description="Filtrar por status de conclusão")] = None,
    tag: Annotated[str | None, Query(description="Filtrar por tag associada")] = None,
    titulo: Annotated[str | None, Query(description="Pesquisar por trecho do título")] = None,
    data_inicio: Annotated[date | None, Query(description="Data inicial (YYYY-MM-DD)")] = None,
    data_fim: Annotated[date | None, Query(description="Data final (YYYY-MM-DD)")] = None,
    ordenar_por: Annotated[OrdenarPor, Query(description="Campo de ordenação")] = OrdenarPor.id,
    ordem: Annotated[Ordem, Query(description="Direção da ordenação (asc ou desc)")] = Ordem.asc,
    pagina: Annotated[int, Query(ge=1, description="Número da página")] = 1,
    limite: Annotated[int, Query(ge=1, le=100, description="Quantidade máxima por página")] = 10,
) -> TarefaListResponse:
    """Lista tarefas com suporte a filtros combináveis, ordenação, paginação e período."""
    return TarefaService.listar_tarefas(
        db,
        concluida=concluida,
        tag=tag,
        titulo=titulo,
        data_inicio=data_inicio,
        data_fim=data_fim,
        ordenar_por=ordenar_por,
        ordem=ordem,
        pagina=pagina,
        limite=limite,
    )


@router.get(
    "/{tarefa_id}",
    response_model=TarefaResponse,
    status_code=HTTPStatus.OK,
    summary="Consultar uma tarefa específica",
)
def obter_tarefa(tarefa_id: int, db: DbSession) -> TarefaResponse:
    """Retorna os detalhes de uma tarefa pelo seu ID."""
    tarefa = TarefaService.obter_tarefa(db, tarefa_id)
    return TarefaResponse.model_validate(tarefa)


@router.put(
    "/{tarefa_id}",
    response_model=TarefaResponse,
    status_code=HTTPStatus.OK,
    summary="Atualizar uma tarefa",
)
def atualizar_tarefa(tarefa_id: int, dados: TarefaUpdate, db: DbSession) -> TarefaResponse:
    """Atualiza os dados de uma tarefa e renova `data_atualizacao` automaticamente."""
    tarefa = TarefaService.atualizar_tarefa(db, tarefa_id, dados)
    return TarefaResponse.model_validate(tarefa)


@router.delete(
    "/{tarefa_id}",
    response_model=Mensagem,
    status_code=HTTPStatus.OK,
    summary="Excluir uma tarefa",
)
def excluir_tarefa(tarefa_id: int, db: DbSession) -> Mensagem:
    """Exclui uma tarefa pelo seu ID."""
    TarefaService.excluir_tarefa(db, tarefa_id)
    return Mensagem(message="Tarefa removida")
