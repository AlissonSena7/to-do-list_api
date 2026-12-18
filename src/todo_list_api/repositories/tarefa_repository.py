from datetime import UTC, datetime, time
from http import HTTPStatus

from fastapi import HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from todo_list_api.models.tarefa import Tarefa
from todo_list_api.schemas.tarefa import (
    FiltroTarefa,
    Ordem,
    OrdenarPor,
    TarefaCreate,
    TarefaPatch,
    TarefaUpdate,
)


class TarefaRepository:
    """Camada de acesso a dados para tarefas."""

    _CAMPOS_ORDENACAO = {
        OrdenarPor.id: Tarefa.id,
        OrdenarPor.titulo: Tarefa.titulo,
        OrdenarPor.data_criacao: Tarefa.data_criacao,
        OrdenarPor.data_atualizacao: Tarefa.data_atualizacao,
    }

    @staticmethod
    def _commit(db: Session) -> None:
        """Efetiva a transação tratando erros de integridade com rollback e HTTP 400."""
        try:
            db.commit()
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(
                status_code=HTTPStatus.BAD_REQUEST,
                detail="Erro de integridade ao salvar tarefa.",
            ) from exc

    @classmethod
    def criar(cls, db: Session, dados: TarefaCreate, usuario_id: int) -> Tarefa:
        """Persiste uma nova tarefa associada ao usuário autenticado."""
        tarefa = Tarefa(
            titulo=dados.titulo,
            descricao=dados.descricao,
            usuario_id=usuario_id,
            concluida=False,
            tags=list(dados.tags),
        )
        db.add(tarefa)
        cls._commit(db)
        db.refresh(tarefa)
        return tarefa

    @staticmethod
    def buscar_por_id(db: Session, tarefa_id: int, usuario_id: int) -> Tarefa | None:
        """Busca uma tarefa pelo seu ID garantindo isolamento por `usuario_id`."""
        stmt = select(Tarefa).where(Tarefa.id == tarefa_id, Tarefa.usuario_id == usuario_id)
        return db.scalar(stmt)

    @classmethod
    def listar(
        cls,
        db: Session,
        usuario_id: int,
        filtro: FiltroTarefa | None = None,
    ) -> tuple[int, list[Tarefa]]:
        """Lista tarefas do usuário aplicando filtros combináveis, ordenação e paginação."""
        criterios = filtro or FiltroTarefa()
        stmt = select(Tarefa).where(Tarefa.usuario_id == usuario_id)
        dialect_name = db.get_bind().dialect.name

        if criterios.concluida is not None:
            stmt = stmt.where(Tarefa.concluida == criterios.concluida)

        if criterios.tag is not None and criterios.tag.strip():
            tag_normalizada = criterios.tag.strip().lower()
            if dialect_name == "postgresql":
                stmt = stmt.where(
                    text(
                        "EXISTS (SELECT 1 FROM unnest(tarefas.tags) AS t WHERE lower(t) = :tag_val)"
                    ).bindparams(tag_val=tag_normalizada)
                )
            else:
                stmt = stmt.where(
                    text(
                        "EXISTS (SELECT 1 FROM json_each(tarefas.tags) "
                        "WHERE lower(value) = :tag_val)"
                    ).bindparams(tag_val=tag_normalizada)
                )

        if criterios.titulo is not None and criterios.titulo.strip():
            stmt = stmt.where(Tarefa.titulo.icontains(criterios.titulo.strip()))

        tzinfo = UTC if dialect_name == "postgresql" else None
        if criterios.data_inicio is not None:
            inicio_dt = datetime.combine(criterios.data_inicio, time.min, tzinfo=tzinfo)
            stmt = stmt.where(Tarefa.data_criacao >= inicio_dt)

        if criterios.data_fim is not None:
            fim_dt = datetime.combine(criterios.data_fim, time.max, tzinfo=tzinfo)
            stmt = stmt.where(Tarefa.data_criacao <= fim_dt)

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = db.scalar(count_stmt) or 0

        coluna = cls._CAMPOS_ORDENACAO[criterios.ordenar_por]
        criterio_ordem = coluna.asc() if criterios.ordem == Ordem.asc else coluna.desc()

        offset = (criterios.pagina - 1) * criterios.limite
        stmt = stmt.order_by(criterio_ordem, Tarefa.id.asc()).offset(offset).limit(criterios.limite)
        tarefas = list(db.scalars(stmt).all())
        return total, tarefas

    @classmethod
    def atualizar(cls, db: Session, tarefa: Tarefa, dados: TarefaUpdate) -> Tarefa:
        """Atualiza todos os dados de uma tarefa e renova `data_atualizacao`."""
        tarefa.titulo = dados.titulo
        tarefa.descricao = dados.descricao
        tarefa.concluida = dados.concluida
        tarefa.tags = list(dados.tags)
        tarefa.data_atualizacao = datetime.now(UTC)

        cls._commit(db)
        db.refresh(tarefa)
        return tarefa

    @classmethod
    def atualizar_parcial(cls, db: Session, tarefa: Tarefa, dados: TarefaPatch) -> Tarefa:
        """Atualiza parcialmente os campos informados (não nulos) de uma tarefa."""
        alteracoes = dados.model_dump(exclude_unset=True, exclude_none=True)
        for campo, valor in alteracoes.items():
            setattr(tarefa, campo, list(valor) if campo == "tags" else valor)
        tarefa.data_atualizacao = datetime.now(UTC)

        cls._commit(db)
        db.refresh(tarefa)
        return tarefa

    @classmethod
    def excluir(cls, db: Session, tarefa: Tarefa) -> None:
        """Remove uma tarefa do banco de dados."""
        db.delete(tarefa)
        cls._commit(db)
