from datetime import datetime
from typing import Any
import uuid

from sqlalchemy.orm import Session

from app.models.auditoria import Auditoria
from app.repositories.auditoria_repo import AuditoriaRepository


class AuditoriaService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AuditoriaRepository(db)

    def registrar(
        self,
        *,
        usuario_id: uuid.UUID,
        acao: str,
        entidade: str,
        entidade_id: uuid.UUID,
        motivo: str | None = None,
        dados_antes: dict[str, Any] | None = None,
        dados_depois: dict[str, Any] | None = None,
    ) -> Auditoria:
        """Grava auditoria na MESMA transação da operação principal (RN-16)."""
        registro = Auditoria(
            usuario_id=usuario_id,
            acao=acao,
            entidade=entidade,
            entidade_id=entidade_id,
            motivo=motivo,
            dados_antes=dados_antes,
            dados_depois=dados_depois,
        )
        return self.repo.add(registro)

    def listar(
        self,
        *,
        usuario_id: uuid.UUID | None = None,
        acao: str | None = None,
        entidade: str | None = None,
        entidade_id: uuid.UUID | None = None,
        data_inicio: datetime | None = None,
        data_fim: datetime | None = None,
        page: int = 1,
        page_size: int = 30,
    ) -> tuple[list[Auditoria], int]:
        return self.repo.list_filtered(
            usuario_id=usuario_id,
            acao=acao,
            entidade=entidade,
            entidade_id=entidade_id,
            data_inicio=data_inicio,
            data_fim=data_fim,
            page=page,
            page_size=page_size,
        )
