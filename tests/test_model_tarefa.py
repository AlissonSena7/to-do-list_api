from datetime import datetime, timedelta

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from todo_list_api.models import NAMING_CONVENTION, Base, Tarefa, Usuario


def test_models_exportados_e_naming_convention() -> None:
    assert "tarefas" in Base.metadata.tables
    assert Base.metadata.naming_convention == NAMING_CONVENTION
    assert Base.metadata.naming_convention["ix"] == "ix_%(column_0_label)s"
    assert Base.metadata.naming_convention["uq"] == "uq_%(table_name)s_%(column_0_name)s"
    assert Base.metadata.naming_convention["ck"] == "ck_%(table_name)s_%(constraint_name)s"
    assert (
        Base.metadata.naming_convention["fk"]
        == "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"
    )
    assert Base.metadata.naming_convention["pk"] == "pk_%(table_name)s"

    tabela = Base.metadata.tables["tarefas"]
    nomes_constraints = {c.name for c in tabela.constraints if c.name is not None}
    assert "ck_tarefas_titulo_nao_vazio" in nomes_constraints
    assert "pk_tarefas" in nomes_constraints


async def test_tarefa_defaults_e_timestamps_no_banco(
    db_session: AsyncSession,
    usuario: Usuario,
) -> None:
    tarefa = Tarefa(
        titulo="Estudar SQLAlchemy 2.0",
        descricao="MappedAsDataclass e Mapped",
        usuario_id=usuario.id,
    )
    db_session.add(tarefa)
    await db_session.commit()
    await db_session.refresh(tarefa)

    assert isinstance(tarefa.id, int)
    assert tarefa.usuario_id == usuario.id
    assert tarefa.concluida is False
    assert tarefa.tags == []
    assert isinstance(tarefa.data_criacao, datetime)
    assert isinstance(tarefa.data_atualizacao, datetime)


async def test_tarefa_onupdate_atualiza_data_atualizacao(
    db_session: AsyncSession,
    usuario: Usuario,
) -> None:
    tarefa = Tarefa(
        titulo="Original",
        descricao="Desc",
        usuario_id=usuario.id,
        tags=["python"],
    )
    db_session.add(tarefa)
    await db_session.commit()
    await db_session.refresh(tarefa)

    passado = tarefa.data_atualizacao - timedelta(minutes=10)
    tarefa.data_atualizacao = passado
    await db_session.commit()
    await db_session.refresh(tarefa)

    tarefa.titulo = "Atualizado"
    await db_session.commit()
    await db_session.refresh(tarefa)

    assert tarefa.data_atualizacao > passado


async def test_check_constraint_rejeita_titulo_vazio(
    db_session: AsyncSession,
    usuario: Usuario,
) -> None:
    tarefa = Tarefa(titulo="   ", descricao="Inválida", usuario_id=usuario.id)
    db_session.add(tarefa)
    with pytest.raises(IntegrityError):
        await db_session.commit()
    await db_session.rollback()
