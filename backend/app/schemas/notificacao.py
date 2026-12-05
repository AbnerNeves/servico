from datetime import datetime
import uuid

from pydantic import BaseModel

from app.models.enums import TipoNotificacao
from app.schemas.common import ORMBase


class NotificacaoOut(ORMBase):
    id: uuid.UUID
    usuario_id: uuid.UUID
    tipo: TipoNotificacao
    titulo: str
    mensagem: str
    referencia_tipo: str | None
    referencia_id: uuid.UUID | None
    lida_em: datetime | None
    criado_em: datetime


class NotificacoesResponse(BaseModel):
    items: list[NotificacaoOut]
    nao_lidas_count: int
