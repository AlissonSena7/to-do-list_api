from datetime import date, datetime, time

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from todo_list_api.models.tarefa import Tarefa, TarefaTag
from todo_list_api.schemas.tarefa import Ordem, OrdenarPor, TarefaCreate, TarefaUpdate


class TarefaRepository:
    """Camada de acesso a dados para tarefas."""

    _CAMPOS_ORDENACAO = {
        OrdenarPor.id: Tarefa.id,
        OrdenarPor.titulo: Tarefa.titulo,
        OrdenarPor.data_criacao: Tarefa.data_criacao,
        OrdenarPor.data_atualizacao: Tarefa.data_atualizacao,
    }

    @staticmethod
    def criar(db: Session, dados: TarefaCreate) -> Tarefa:
        """Persiste uma nova tarefa com suas tags no banco de dados."""
        agora = datetime.now()
        tarefa = Tarefa(
            titulo=dados.titulo,
            descricao=dados.descricao,
            concluida=False,
            data_criacao=agora,
            data_atualizacao=agora,
            tag_rel=[TarefaTag(nome=nome) for nome in dados.tags],
        )
        db.add(tarefa)
        db.commit()
        db.refresh(tarefa)
        return tarefa

    @staticmethod
    def buscar_por_id(db: Session, tarefa_id: int) -> Tarefa | None:
        """Busca uma tarefa pelo seu identificador único."""
        stmt = select(Tarefa).where(Tarefa.id == tarefa_id)
        return db.scalar(stmt)

    @classmethod
    def listar(
        cls,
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
    ) -> tuple[int, list[Tarefa]]:
        """Lista tarefas aplicando filtros combináveis, ordenação e paginação."""
        stmt = select(Tarefa)

        if concluida is not None:
            stmt = stmt.where(Tarefa.concluida == concluida)

        if tag is not None and tag.strip():
            tag_normalizada = tag.strip().lower()
            stmt = stmt.where(Tarefa.tag_rel.any(func.lower(TarefaTag.nome) == tag_normalizada))

        if titulo is not None and titulo.strip():
            stmt = stmt.where(Tarefa.titulo.ilike(f"%{titulo.strip()}%"))

        if data_inicio is not None:
            stmt = stmt.where(Tarefa.data_criacao >= datetime.combine(data_inicio, time.min))

        if data_fim is not None:
            stmt = stmt.where(Tarefa.data_criacao <= datetime.combine(data_fim, time.max))

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = db.scalar(count_stmt) or 0

        coluna = cls._CAMPOS_ORDENACAO[ordenar_por]
        criterio_ordem = coluna.asc() if ordem == Ordem.asc else coluna.desc()

        offset = (pagina - 1) * limite
        stmt = stmt.order_by(criterio_ordem, Tarefa.id.asc()).offset(offset).limit(limite)
        tarefas = list(db.scalars(stmt).all())
        return total, tarefas

    @staticmethod
    def atualizar(db: Session, tarefa: Tarefa, dados: TarefaUpdate) -> Tarefa:
        """Atualiza os dados de uma tarefa e renova `data_atualizacao`."""
        tarefa.titulo = dados.titulo
        tarefa.descricao = dados.descricao
        tarefa.concluida = dados.concluida
        tarefa.data_atualizacao = datetime.now()
        tarefa.tag_rel = [TarefaTag(nome=nome) for nome in dados.tags]

        db.commit()
        db.refresh(tarefa)
        return tarefa

    @staticmethod
    def excluir(db: Session, tarefa: Tarefa) -> None:
        """Remove uma tarefa do banco de dados."""
        db.delete(tarefa)
        db.commit()
