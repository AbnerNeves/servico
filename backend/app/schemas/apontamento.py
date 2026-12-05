from datetime import datetime
import uuid

from pydantic import BaseModel, Field

from app.models.enums import CategoriaApontamento, StatusApontamento
from app.schemas.common import ORMBase, UsuarioResumo


class ApontamentoCreate(BaseModel):
    categoria: CategoriaApontamento
    descricao: str = Field(min_length=1, max_length=5000)
    ocorrido_em: datetime
    motivo: str | None = Field(default=None, max_length=1000)


class ApontamentoUpdate(BaseModel):
    categoria: CategoriaApontamento | None = None
    descricao: str | None = Field(default=None, min_length=1, max_length=5000)
    ocorrido_em: datetime | None = None
    motivo: str | None = Field(default=None, max_length=1000)


class ApontamentoCancelarRequest(BaseModel):
    motivo: str | None = Field(default=None, max_length=1000)


class ApontamentoOut(ORMBase):
    id: uuid.UUID
    caderno_id: uuid.UUID
    autor_id: uuid.UUID
    autor: UsuarioResumo
    categoria: CategoriaApontamento
    descricao: str
    ocorrido_em: datetime
    registrado_em: datetime
    status: StatusApontamento
    criado_em: datetime
    atualizado_em: datetime
