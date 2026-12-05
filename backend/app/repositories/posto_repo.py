import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.posto import Posto


class PostoRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, posto_id: uuid.UUID) -> Posto | None:
        return self.db.get(Posto, posto_id)

    def get_by_nome(self, nome: str) -> Posto | None:
        return self.db.scalar(select(Posto).where(func.lower(Posto.nome) == nome.lower().strip()))

    def list_all(self, apenas_ativos: bool | None = None) -> list[Posto]:
        stmt = select(Posto).order_by(Posto.nome.asc())
        if apenas_ativos is True:
            stmt = stmt.where(Posto.ativo.is_(True))
        elif apenas_ativos is False:
            stmt = stmt.where(Posto.ativo.is_(False))
        return list(self.db.scalars(stmt).all())

    def add(self, posto: Posto) -> Posto:
        self.db.add(posto)
        self.db.flush()
        return posto
