from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import asdict
from datetime import datetime

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from tests.factories import TarefaFactory
from todo_list_api.models import Tarefa, Usuario


async def test_criar_tarefa(
    session: AsyncSession,
    mock_db_time: Callable[..., AbstractContextManager[datetime]],
    usuario: Usuario,
) -> None:
    with mock_db_time(model=Tarefa) as time:
        nova_tarefa = Tarefa(
            titulo="Estudar SQLAlchemy",
            descricao="Testar persistência com SQLAlchemy Async",
            usuario_id=usuario.id,
            tags=["estudo", "db"],
        )
        session.add(nova_tarefa)
        await session.commit()

    tarefa = await session.scalar(select(Tarefa).where(Tarefa.titulo == "Estudar SQLAlchemy"))

    assert tarefa is not None
    expected_time = time.replace(tzinfo=None) if tarefa.data_criacao.tzinfo is None else time
    assert asdict(tarefa) == {
        "id": 1,
        "titulo": "Estudar SQLAlchemy",
        "descricao": "Testar persistência com SQLAlchemy Async",
        "usuario_id": usuario.id,
        "concluida": False,
        "tags": ["estudo", "db"],
        "data_criacao": expected_time,
        "data_atualizacao": expected_time,
    }


async def test_cascade_delete_usuario_remove_tarefas(
    session: AsyncSession,
    usuario: Usuario,
) -> None:
    qtd_tarefas = 3
    tarefas = TarefaFactory.create_batch(qtd_tarefas, usuario_id=usuario.id)
    session.add_all(tarefas)
    await session.commit()

    await session.refresh(usuario)
    assert len(usuario.tarefas) == qtd_tarefas

    await session.delete(usuario)
    await session.commit()

    restantes = list(
        (await session.scalars(select(Tarefa).where(Tarefa.usuario_id == usuario.id))).all()
    )
    assert restantes == []


async def test_foreign_key_rejeita_usuario_inexistente(session: AsyncSession) -> None:
    tarefa_orfa = Tarefa(
        titulo="Tarefa órfã",
        descricao="Usuário inexistente",
        usuario_id=9999,
    )
    session.add(tarefa_orfa)

    with pytest.raises(IntegrityError):
        await session.commit()
    await session.rollback()
