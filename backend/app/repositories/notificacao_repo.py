from datetime import datetime
import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.notificacao import Notificacao


class NotificacaoRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, notificacao_id: uuid.UUID) -> Notificacao | None:
        return self.db.get(Notificacao, notificacao_id)

    def list_by_usuario(
        self,
        usuario_id: uuid.UUID,
        *,
        apenas_nao_lidas: bool = False,
        limit: int = 50,
    ) -> list[Notificacao]:
        stmt = select(Notificacao).where(Notificacao.usuario_id == usuario_id)
        if apenas_nao_lidas:
            stmt = stmt.where(Notificacao.lida_em.is_(None))
        stmt = stmt.order_by(Notificacao.criado_em.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def count_nao_lidas(self, usuario_id: uuid.UUID) -> int:
        return (
            self.db.scalar(
                select(func.count(Notificacao.id)).where(
                    Notificacao.usuario_id == usuario_id,
                    Notificacao.lida_em.is_(None),
                )
            )
            or 0
        )

    def mark_all_read(self, usuario_id: uuid.UUID, when: datetime) -> int:
        result = self.db.execute(
            update(Notificacao)
            .where(
                Notificacao.usuario_id == usuario_id,
                Notificacao.lida_em.is_(None),
            )
            .values(lida_em=when)
        )
        return int(result.rowcount or 0)

    def add(self, notificacao: Notificacao) -> Notificacao:
        self.db.add(notificacao)
        self.db.flush()
        return notificacao
