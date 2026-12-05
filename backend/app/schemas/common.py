from datetime import datetime
from typing import Any, Generic, TypeVar
import uuid

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class ORMBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int


class UsuarioResumo(ORMBase):
    id: uuid.UUID
    login: str
    nome: str
    perfil: str


class PostoResumo(ORMBase):
    id: uuid.UUID
    nome: str
    ativo: bool


class ErrorResponse(BaseModel):
    codigo: str
    mensagem: str
    detalhes: dict[str, Any] = {}


class MensagemResponse(BaseModel):
    mensagem: str
    detalhes: dict[str, Any] = {}


class TimestampFields(ORMBase):
    id: uuid.UUID
    criado_em: datetime
    atualizado_em: datetime
