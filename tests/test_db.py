from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import asdict
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from todo_list_api.models import Tarefa


def test_criar_tarefa(
    session: Session,
    mock_db_time: Callable[..., AbstractContextManager[datetime]],
) -> None:
    with mock_db_time(model=Tarefa) as time:
        nova_tarefa = Tarefa(
            titulo="Estudar SQLAlchemy",
            descricao="Testar persistência com SQLite em memória",
            tags=["estudo", "db"],
        )
        session.add(nova_tarefa)
        session.commit()

    tarefa = session.scalar(select(Tarefa).where(Tarefa.titulo == "Estudar SQLAlchemy"))

    assert tarefa is not None
    expected_time = time.replace(tzinfo=None) if tarefa.data_criacao.tzinfo is None else time
    assert asdict(tarefa) == {
        "id": 1,
        "titulo": "Estudar SQLAlchemy",
        "descricao": "Testar persistência com SQLite em memória",
        "concluida": False,
        "tags": ["estudo", "db"],
        "data_criacao": expected_time,
        "data_atualizacao": expected_time,
    }
