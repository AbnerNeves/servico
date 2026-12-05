from datetime import datetime
from typing import Any
import uuid

from pydantic import BaseModel, Field

from app.models.enums import StatusCaderno
from app.schemas.apontamento import ApontamentoOut
from app.schemas.common import ORMBase, PostoResumo, UsuarioResumo
from app.schemas.pendencia import PendenciaOut


class CadernoAbrirRequest(BaseModel):
    posto_id: uuid.UUID | None = None


class CadernoUpdateRequest(BaseModel):
    resumo_fechamento: str | None = Field(default=None, max_length=5000)
    motivo: str | None = Field(default=None, max_length=1000)


class CadernoFecharRequest(BaseModel):
    resumo_fechamento: str = Field(min_length=5, max_length=5000)


class CadernoRedirecionarRequest(BaseModel):
    novo_posto_id: uuid.UUID
    motivo: str = Field(min_length=10, max_length=1000)


class CadernoReabrirRequest(BaseModel):
    motivo: str = Field(min_length=10, max_length=1000)


class CadernoAnteriorResumo(BaseModel):
    id: uuid.UUID
    autor_nome: str
    aberto_em: datetime
    fechado_em: datetime | None


class CadernoListItem(ORMBase):
    id: uuid.UUID
    posto_id: uuid.UUID
    posto: PostoResumo
    autor_id: uuid.UUID
    autor: UsuarioResumo
    status: StatusCaderno
    aberto_em: datetime
    fechado_em: datetime | None
    fechado_por: uuid.UUID | None
    usuario_fechamento: UsuarioResumo | None
    resumo_fechamento: str | None
    recebido_em: datetime | None
    recebido_por: uuid.UUID | None
    usuario_recebimento: UsuarioResumo | None
    criado_em: datetime
    atualizado_em: datetime


class CadernoDetailOut(CadernoListItem):
    apontamentos: list[ApontamentoOut] = []
    pendencias_atuais: list[PendenciaOut] = []
    pendencias_snapshot: list[dict[str, Any]] | None = None
    caderno_anterior: CadernoAnteriorResumo | None = None
    pode_editar: bool = False
    pode_receber: bool = False
    aviso_recebimento: str | None = None
    caderno_recebido_id: uuid.UUID | None = None
