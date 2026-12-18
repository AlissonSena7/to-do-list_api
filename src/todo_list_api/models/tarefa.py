from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from todo_list_api.models.base import Base

TagsType = JSON().with_variant(ARRAY(String(30)), "postgresql")


class Tarefa(Base):
    """Modelo ORM que representa uma tarefa na tabela `tarefas`."""

    __tablename__ = "tarefas"
    __table_args__ = (CheckConstraint("length(trim(titulo)) >= 1", name="titulo_nao_vazio"),)

    id: Mapped[int] = mapped_column(primary_key=True, init=False)
    titulo: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"), nullable=False, index=True)
    concluida: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
        nullable=False,
        index=True,
    )
    tags: Mapped[list[str]] = mapped_column(
        TagsType,
        default_factory=list,
        nullable=False,
    )
    data_criacao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        init=False,
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    data_atualizacao: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        init=False,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        index=True,
    )
