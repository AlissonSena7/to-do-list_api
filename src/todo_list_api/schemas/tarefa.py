from datetime import date, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_TAG_LENGTH = 30


class OrdenarPor(StrEnum):
    """Campos permitidos para ordenação de tarefas."""

    id = "id"
    titulo = "titulo"
    data_criacao = "data_criacao"
    data_atualizacao = "data_atualizacao"


class Ordem(StrEnum):
    """Direções de ordenação permitidas."""

    asc = "asc"
    desc = "desc"


def _normalizar_tags(tags: list[str]) -> list[str]:
    """Remove espaços extras, ignora tags vazias e elimina duplicatas preservando a ordem."""
    vistos: set[str] = set()
    resultado: list[str] = []
    for tag in tags:
        limpa = tag.strip()
        if len(limpa) > MAX_TAG_LENGTH:
            raise ValueError("Cada tag deve ter no máximo 30 caracteres.")
        chave = limpa.lower()
        if limpa and chave not in vistos:
            vistos.add(chave)
            resultado.append(limpa)
    return resultado


class TarefaBase(BaseModel):
    """Campos compartilhados entre criação e atualização de tarefas."""

    titulo: str = Field(..., min_length=1, max_length=100, description="Título da tarefa")
    descricao: str = Field(
        default="",
        max_length=500,
        description="Descrição detalhada da tarefa",
    )
    tags: list[str] = Field(default_factory=list, description="Lista de tags da tarefa")

    @field_validator("titulo")
    @classmethod
    def validar_titulo(cls, valor: str) -> str:
        """Garante que o título não contenha apenas espaços em branco."""
        limpo = valor.strip()
        if not limpo:
            raise ValueError("O título não pode ser vazio.")
        return limpo

    @field_validator("tags")
    @classmethod
    def validar_tags(cls, valor: list[str]) -> list[str]:
        """Normaliza a lista de tags."""
        return _normalizar_tags(valor)


class TarefaCreate(TarefaBase):
    """Payload para criação de uma nova tarefa."""


class TarefaUpdate(TarefaBase):
    """Payload para atualização completa de uma tarefa existente."""

    concluida: bool = Field(..., description="Indica se a tarefa foi concluída")


class TarefaPatch(BaseModel):
    """Payload para atualização parcial de uma tarefa existente."""

    titulo: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="Título da tarefa",
    )
    descricao: str | None = Field(
        default=None,
        max_length=500,
        description="Descrição detalhada da tarefa",
    )
    concluida: bool | None = Field(
        default=None,
        description="Indica se a tarefa foi concluída",
    )
    tags: list[str] | None = Field(
        default=None,
        description="Lista de tags da tarefa",
    )

    @field_validator("titulo")
    @classmethod
    def validar_titulo(cls, valor: str | None) -> str | None:
        """Garante que o título, quando informado, não contenha apenas espaços em branco."""
        if valor is None:
            return None
        limpo = valor.strip()
        if not limpo:
            raise ValueError("O título não pode ser vazio.")
        return limpo

    @field_validator("tags")
    @classmethod
    def validar_tags(cls, valor: list[str] | None) -> list[str] | None:
        """Normaliza a lista de tags quando informada."""
        if valor is None:
            return None
        return _normalizar_tags(valor)


class TarefaResponse(BaseModel):
    """Representação pública de uma tarefa retornada pela API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    descricao: str
    concluida: bool
    tags: list[str]
    data_criacao: datetime
    data_atualizacao: datetime


class TarefaListResponse(BaseModel):
    """Envelope paginado para listagem de tarefas."""

    pagina: int
    limite: int
    total: int
    tarefas: list[TarefaResponse]


class Mensagem(BaseModel):
    """Mensagem simples de retorno da API."""

    message: str


class FiltroPagina(BaseModel):
    """Parâmetros de paginação compartilhados para listagens."""

    model_config = ConfigDict(extra="forbid")

    pagina: int = Field(1, ge=1, description="Número da página")
    limite: int = Field(10, ge=1, le=100, description="Quantidade máxima por página")


class FiltroTarefa(FiltroPagina):
    """Parâmetros de consulta para filtragem, ordenação e paginação de tarefas."""

    concluida: bool | None = Field(default=None, description="Filtrar por status de conclusão")
    tag: str | None = Field(
        default=None,
        min_length=1,
        max_length=30,
        description="Filtrar por tag associada",
    )
    titulo: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description="Pesquisar por trecho do título",
    )
    data_inicio: date | None = Field(default=None, description="Data inicial (YYYY-MM-DD)")
    data_fim: date | None = Field(default=None, description="Data final (YYYY-MM-DD)")
    ordenar_por: OrdenarPor = Field(default=OrdenarPor.id, description="Campo de ordenação")
    ordem: Ordem = Field(default=Ordem.asc, description="Direção da ordenação (asc ou desc)")
