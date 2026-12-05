from datetime import datetime
import uuid

from pydantic import BaseModel, Field

from app.schemas.common import ORMBase


class PostoCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    ativo: bool = True


class PostoUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=120)
    ativo: bool | None = None


class PostoOut(ORMBase):
    id: uuid.UUID
    nome: str
    ativo: bool
    criado_em: datetime
    atualizado_em: datetime
    caderno_aberto_id: uuid.UUID | None = None
    caderno_aberto_autor_nome: str | None = None
    pendencias_abertas_count: int = 0
