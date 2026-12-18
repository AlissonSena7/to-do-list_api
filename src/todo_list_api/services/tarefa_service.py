from http import HTTPStatus

from fastapi import HTTPException
from sqlalchemy.orm import Session

from todo_list_api.models.tarefa import Tarefa
from todo_list_api.repositories.tarefa_repository import TarefaRepository
from todo_list_api.schemas.tarefa import (
    FiltroTarefa,
    TarefaCreate,
    TarefaListResponse,
    TarefaResponse,
    TarefaUpdate,
)


class TarefaService:
    """Camada de regras de negócio para gerenciamento de tarefas."""

    @staticmethod
    def criar_tarefa(db: Session, dados: TarefaCreate) -> Tarefa:
        """Cria uma nova tarefa."""
        return TarefaRepository.criar(db, dados)

    @staticmethod
    def obter_tarefa(db: Session, tarefa_id: int) -> Tarefa:
        """Obtém uma tarefa pelo ID ou lança 404 caso não exista."""
        tarefa = TarefaRepository.buscar_por_id(db, tarefa_id)
        if tarefa is None:
            raise HTTPException(
                status_code=HTTPStatus.NOT_FOUND,
                detail=f"Tarefa com id {tarefa_id} não encontrada.",
            )
        return tarefa

    @staticmethod
    def listar_tarefas(
        db: Session,
        filtro: FiltroTarefa | None = None,
    ) -> TarefaListResponse:
        """Valida parâmetros de consulta e retorna a listagem paginada."""
        criterios = filtro or FiltroTarefa()
        if (
            criterios.data_inicio is not None
            and criterios.data_fim is not None
            and criterios.data_inicio > criterios.data_fim
        ):
            raise HTTPException(
                status_code=HTTPStatus.BAD_REQUEST,
                detail="data_inicio não pode ser maior que data_fim.",
            )

        total, tarefas = TarefaRepository.listar(db, criterios)
        return TarefaListResponse(
            pagina=criterios.pagina,
            limite=criterios.limite,
            total=total,
            tarefas=[TarefaResponse.model_validate(item) for item in tarefas],
        )

    @classmethod
    def atualizar_tarefa(cls, db: Session, tarefa_id: int, dados: TarefaUpdate) -> Tarefa:
        """Atualiza uma tarefa existente ou lança 404 caso não exista."""
        tarefa = cls.obter_tarefa(db, tarefa_id)
        return TarefaRepository.atualizar(db, tarefa, dados)

    @classmethod
    def excluir_tarefa(cls, db: Session, tarefa_id: int) -> None:
        """Exclui uma tarefa existente ou lança 404 caso não exista."""
        tarefa = cls.obter_tarefa(db, tarefa_id)
        TarefaRepository.excluir(db, tarefa)
