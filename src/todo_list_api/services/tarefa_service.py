from http import HTTPStatus

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from todo_list_api.models.tarefa import Tarefa
from todo_list_api.repositories.tarefa_repository import TarefaRepository
from todo_list_api.schemas.tarefa import (
    FiltroTarefa,
    TarefaCreate,
    TarefaListResponse,
    TarefaPatch,
    TarefaResponse,
    TarefaUpdate,
)


class TarefaService:
    """Camada de regras de negócio assíncrona para gerenciamento de tarefas."""

    @staticmethod
    async def criar_tarefa(db: AsyncSession, dados: TarefaCreate, usuario_id: int) -> Tarefa:
        """Cria uma nova tarefa pertencente ao usuário autenticado."""
        return await TarefaRepository.criar(db, dados, usuario_id)

    @staticmethod
    async def obter_tarefa(db: AsyncSession, tarefa_id: int, usuario_id: int) -> Tarefa:
        """Obtém uma tarefa do usuário pelo ID ou lança 404 caso não exista."""
        tarefa = await TarefaRepository.buscar_por_id(db, tarefa_id, usuario_id)
        if tarefa is None:
            raise HTTPException(
                status_code=HTTPStatus.NOT_FOUND,
                detail=f"Tarefa com id {tarefa_id} não encontrada.",
            )
        return tarefa

    @staticmethod
    async def listar_tarefas(
        db: AsyncSession,
        usuario_id: int,
        filtro: FiltroTarefa | None = None,
    ) -> TarefaListResponse:
        """Valida parâmetros de consulta e retorna a listagem paginada do usuário."""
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

        total, tarefas = await TarefaRepository.listar(db, usuario_id, criterios)
        return TarefaListResponse(
            pagina=criterios.pagina,
            limite=criterios.limite,
            total=total,
            tarefas=[TarefaResponse.model_validate(item) for item in tarefas],
        )

    @classmethod
    async def atualizar_tarefa(
        cls,
        db: AsyncSession,
        tarefa_id: int,
        dados: TarefaUpdate,
        usuario_id: int,
    ) -> Tarefa:
        """Atualiza uma tarefa existente do usuário ou lança 404 caso não exista."""
        tarefa = await cls.obter_tarefa(db, tarefa_id, usuario_id)
        return await TarefaRepository.atualizar(db, tarefa, dados)

    @classmethod
    async def atualizar_tarefa_parcial(
        cls,
        db: AsyncSession,
        tarefa_id: int,
        dados: TarefaPatch,
        usuario_id: int,
    ) -> Tarefa:
        """Atualiza parcialmente uma tarefa existente do usuário ou lança 404."""
        tarefa = await cls.obter_tarefa(db, tarefa_id, usuario_id)
        return await TarefaRepository.atualizar_parcial(db, tarefa, dados)

    @classmethod
    async def excluir_tarefa(cls, db: AsyncSession, tarefa_id: int, usuario_id: int) -> None:
        """Exclui uma tarefa existente do usuário ou lança 404 caso não exista."""
        tarefa = await cls.obter_tarefa(db, tarefa_id, usuario_id)
        await TarefaRepository.excluir(db, tarefa)
