from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from todo_list_api.db.base import Base


class Tarefa(Base):
    """Modelo ORM que representa uma tarefa na tabela `tarefas`."""

    __tablename__ = "tarefas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    titulo: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    descricao: Mapped[str] = mapped_column(Text, nullable=False, default="")
    concluida: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    data_criacao: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.now,
        index=True,
    )
    data_atualizacao: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.now,
        onupdate=datetime.now,
        index=True,
    )

    tag_rel: Mapped[list[TarefaTag]] = relationship(
        "TarefaTag",
        back_populates="tarefa",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    @property
    def tags(self) -> list[str]:
        """Retorna os nomes das tags associadas à tarefa."""
        return [item.nome for item in self.tag_rel]


class TarefaTag(Base):
    """Modelo ORM que representa uma etiqueta associada a uma tarefa."""

    __tablename__ = "tarefa_tags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tarefa_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("tarefas.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    nome: Mapped[str] = mapped_column(String(100), nullable=False, index=True)

    tarefa: Mapped[Tarefa] = relationship("Tarefa", back_populates="tag_rel")
