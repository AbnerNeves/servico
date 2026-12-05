from datetime import datetime
from typing import Any
import uuid

from app.schemas.common import ORMBase, UsuarioResumo


class AuditoriaOut(ORMBase):
    id: uuid.UUID
    usuario_id: uuid.UUID
    usuario: UsuarioResumo
    acao: str
    entidade: str
    entidade_id: uuid.UUID
    motivo: str | None
    dados_antes: dict[str, Any] | None
    dados_depois: dict[str, Any] | None
    criado_em: datetime
