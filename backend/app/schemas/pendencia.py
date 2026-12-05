from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, Field

from app.models.enums import PrioridadePendencia, StatusPendencia, TipoEventoPendencia
from app.schemas.common import ORMBase, PostoResumo, UsuarioResumo


class PendenciaCreate(BaseModel):
    titulo: str = Field(min_length=2, max_length=200)
    descricao: str = Field(min_length=1, max_length=5000)
    prioridade: PrioridadePendencia = PrioridadePendencia.MEDIA
    prazo: datetime | None = None


class PendenciaUpdate(BaseModel):
    titulo: str | None = Field(default=None, min_length=2, max_length=200)
    descricao: str | None = Field(default=None, min_length=1, max_length=5000)
    prioridade: PrioridadePendencia | None = None
    prazo: datetime | None = None
    limpar_prazo: bool = False


class PendenciaComentarioRequest(BaseModel):
    comentario: str = Field(min_length=1, max_length=2000)


class PendenciaFinalizarRequest(BaseModel):
    comentario: str | None = Field(default=None, max_length=2000)


class PendenciaTransferirRequest(BaseModel):
    novo_posto_id: uuid.UUID
    motivo: str = Field(min_length=10, max_length=1000)


class PendenciaOut(ORMBase):
    id: uuid.UUID
    posto_id: uuid.UUID
    posto: PostoResumo
    titulo: str
    descricao: str
    prioridade: PrioridadePendencia
    prazo: datetime | None
    status: StatusPendencia
    criado_por: uuid.UUID
    criador: UsuarioResumo
    concluido_em: datetime | None
    concluido_por: uuid.UUID | None
    concluidor: UsuarioResumo | None
    concluido_caderno_id: uuid.UUID | None
    origem_apontamento_id: uuid.UUID | None = None
    criado_em: datetime
    atualizado_em: datetime


class PendenciaEventoOut(ORMBase):
    id: uuid.UUID
    pendencia_id: uuid.UUID
    usuario_id: uuid.UUID
    usuario: UsuarioResumo
    tipo: TipoEventoPendencia
    comentario: str | None
    dados: dict[str, Any] | None
    criado_em: datetime
