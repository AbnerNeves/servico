from datetime import datetime
import uuid

from pydantic import BaseModel, Field

from app.models.enums import CategoriaApontamento, PrioridadePendencia, StatusApontamento
from app.schemas.common import ORMBase, UsuarioResumo


class ApontamentoCreate(BaseModel):
    categoria: CategoriaApontamento
    descricao: str = Field(min_length=1, max_length=5000)
    link: str | None = Field(default=None, max_length=2048)
    ocorrido_em: datetime
    motivo: str | None = Field(default=None, max_length=1000)


class ApontamentoUpdate(BaseModel):
    categoria: CategoriaApontamento | None = None
    descricao: str | None = Field(default=None, min_length=1, max_length=5000)
    link: str | None = Field(default=None, max_length=2048)
    limpar_link: bool = False
    ocorrido_em: datetime | None = None
    motivo: str | None = Field(default=None, max_length=1000)


class ApontamentoCancelarRequest(BaseModel):
    motivo: str | None = Field(default=None, max_length=1000)


class ApontamentoParaPendenciaRequest(BaseModel):
    titulo: str = Field(min_length=2, max_length=200)
    descricao: str | None = Field(default=None, min_length=1, max_length=5000)
    prioridade: PrioridadePendencia = PrioridadePendencia.MEDIA
    prazo: datetime | None = None


class ApontamentoOut(ORMBase):
    id: uuid.UUID
    caderno_id: uuid.UUID
    autor_id: uuid.UUID
    autor: UsuarioResumo
    categoria: CategoriaApontamento
    descricao: str
    link: str | None = None
    ocorrido_em: datetime
    registrado_em: datetime
    status: StatusApontamento
    criado_em: datetime
    atualizado_em: datetime
