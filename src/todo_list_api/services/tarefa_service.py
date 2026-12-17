from datetime import date

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from todo_list_api.models.tarefa import Tarefa
from todo_list_api.repositories.tarefa_repository import TarefaRepository
from todo_list_api.schemas.tarefa import (
    Ordem,
    OrdenarPor,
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
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Tarefa com id {tarefa_id} não encontrada.",
            )
        return tarefa

    @staticmethod
    def listar_tarefas(
        db: Session,
        *,
        concluida: bool | None = None,
        tag: str | None = None,
        titulo: str | None = None,
        data_inicio: date | None = None,
        data_fim: date | None = None,
        ordenar_por: OrdenarPor = OrdenarPor.id,
        ordem: Ordem = Ordem.asc,
        pagina: int = 1,
        limite: int = 10,
    ) -> TarefaListResponse:
        """Valida parâmetros de consulta e retorna a listagem paginada."""
        if data_inicio is not None and data_fim is not None and data_inicio > data_fim:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="data_inicio não pode ser maior que data_fim.",
            )

        total, tarefas = TarefaRepository.listar(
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
        return TarefaListResponse(
            pagina=pagina,
            limite=limite,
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
