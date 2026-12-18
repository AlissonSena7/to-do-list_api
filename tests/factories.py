import factory
import factory.fuzzy

from todo_list_api.models import Tarefa


class TarefaFactory(factory.Factory):
    """Factory para geração de tarefas em massa nos testes."""

    class Meta:
        model = Tarefa

    titulo = factory.Sequence(lambda n: f"Tarefa {n + 1:02d}")
    descricao = factory.Faker("sentence", nb_words=6, locale="pt_BR")
    usuario_id = 1
    concluida = factory.fuzzy.FuzzyChoice([True, False])
    tags = factory.LazyFunction(lambda: ["geral"])
