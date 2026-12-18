from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UsuarioBase(BaseModel):
    """Campos compartilhados entre criação e atualização de usuários."""

    nome: str = Field(..., min_length=1, max_length=100, description="Nome do usuário")
    email: EmailStr = Field(..., description="E-mail único do usuário")

    @field_validator("nome")
    @classmethod
    def validar_nome(cls, valor: str) -> str:
        """Garante que o nome não contenha apenas espaços em branco."""
        limpo = valor.strip()
        if not limpo:
            raise ValueError("O nome não pode ser vazio.")
        return limpo


class UsuarioCreate(UsuarioBase):
    """Payload para cadastro de um novo usuário."""

    senha: str = Field(..., min_length=1, max_length=128, description="Senha do usuário")


class UsuarioUpdate(UsuarioBase):
    """Payload para atualização dos dados de um usuário."""

    senha: str = Field(..., min_length=1, max_length=128, description="Nova senha do usuário")


class UsuarioResponse(BaseModel):
    """Representação pública de um usuário (nunca expõe `senha_hash`)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    email: EmailStr
    criado_em: datetime
    atualizado_em: datetime


class Token(BaseModel):
    """Resposta de autenticação contendo o token JWT Bearer."""

    access_token: str
    token_type: str
