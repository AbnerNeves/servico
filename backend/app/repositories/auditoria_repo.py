from datetime import datetime
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.auditoria import Auditoria


class AuditoriaRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, registro: Auditoria) -> Auditoria:
        self.db.add(registro)
        self.db.flush()
        return registro

    def list_filtered(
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
        stmt = select(Auditoria)
        if usuario_id is not None:
            stmt = stmt.where(Auditoria.usuario_id == usuario_id)
        if acao:
            stmt = stmt.where(Auditoria.acao == acao)
        if entidade:
            stmt = stmt.where(Auditoria.entidade == entidade)
        if entidade_id is not None:
            stmt = stmt.where(Auditoria.entidade_id == entidade_id)
        if data_inicio is not None:
            stmt = stmt.where(Auditoria.criado_em >= data_inicio)
        if data_fim is not None:
            stmt = stmt.where(Auditoria.criado_em <= data_fim)

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(Auditoria.criado_em.desc())
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
        )
        return items, total
