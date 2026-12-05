import uuid

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.enums import PrioridadePendencia, StatusPendencia
from app.models.pendencia import Pendencia, PendenciaEvento


class PendenciaRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, pendencia_id: uuid.UUID) -> Pendencia | None:
        return self.db.get(Pendencia, pendencia_id)

    def _priority_order_expr(self):
        return case(
            (Pendencia.prioridade == PrioridadePendencia.CRITICA, 4),
            (Pendencia.prioridade == PrioridadePendencia.ALTA, 3),
            (Pendencia.prioridade == PrioridadePendencia.MEDIA, 2),
            (Pendencia.prioridade == PrioridadePendencia.BAIXA, 1),
            else_=0,
        )

    def list_by_posto(
        self,
        posto_id: uuid.UUID,
        *,
        status: StatusPendencia | None = None,
    ) -> list[Pendencia]:
        stmt = select(Pendencia).where(Pendencia.posto_id == posto_id)
        if status is not None:
            stmt = stmt.where(Pendencia.status == status)

        # RN-04: prioridade DESC, prazo ASC NULLS LAST, criado_em ASC
        stmt = stmt.order_by(
            self._priority_order_expr().desc(),
            case((Pendencia.prazo.is_(None), 1), else_=0).asc(),
            Pendencia.prazo.asc(),
            Pendencia.criado_em.asc(),
        )
        return list(self.db.scalars(stmt).all())

    def count_abertas_por_posto(self) -> dict[uuid.UUID, int]:
        rows = self.db.execute(
            select(Pendencia.posto_id, func.count(Pendencia.id))
            .where(Pendencia.status == StatusPendencia.PENDENTE)
            .group_by(Pendencia.posto_id)
        ).all()
        return {posto_id: count for posto_id, count in rows}

    def list_eventos(self, pendencia_id: uuid.UUID) -> list[PendenciaEvento]:
        return list(
            self.db.scalars(
                select(PendenciaEvento)
                .where(PendenciaEvento.pendencia_id == pendencia_id)
                .order_by(PendenciaEvento.criado_em.asc())
            ).all()
        )

    def add(self, pendencia: Pendencia) -> Pendencia:
        self.db.add(pendencia)
        self.db.flush()
        return pendencia

    def add_evento(self, evento: PendenciaEvento) -> PendenciaEvento:
        self.db.add(evento)
        self.db.flush()
        return evento
