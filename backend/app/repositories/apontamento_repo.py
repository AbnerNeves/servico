import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.apontamento import Apontamento


class ApontamentoRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, apontamento_id: uuid.UUID) -> Apontamento | None:
        return self.db.get(Apontamento, apontamento_id)

    def list_by_caderno(self, caderno_id: uuid.UUID) -> list[Apontamento]:
        return list(
            self.db.scalars(
                select(Apontamento)
                .where(Apontamento.caderno_id == caderno_id)
                .order_by(Apontamento.ocorrido_em.asc(), Apontamento.registrado_em.asc())
            ).all()
        )

    def add(self, apontamento: Apontamento) -> Apontamento:
        self.db.add(apontamento)
        self.db.flush()
        return apontamento
