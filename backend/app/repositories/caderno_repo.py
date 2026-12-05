from datetime import datetime
import uuid

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.models.caderno import Caderno
from app.models.enums import StatusCaderno


class CadernoRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, caderno_id: uuid.UUID) -> Caderno | None:
        return self.db.get(Caderno, caderno_id)

    def get_aberto_no_posto(self, posto_id: uuid.UUID) -> Caderno | None:
        return self.db.scalar(
            select(Caderno).where(
                Caderno.posto_id == posto_id,
                Caderno.status == StatusCaderno.ABERTO,
            )
        )

    def get_aberto_do_autor_no_posto(
        self, posto_id: uuid.UUID, autor_id: uuid.UUID
    ) -> Caderno | None:
        return self.db.scalar(
            select(Caderno).where(
                Caderno.posto_id == posto_id,
                Caderno.autor_id == autor_id,
                Caderno.status == StatusCaderno.ABERTO,
            )
        )

    def list_abertos_do_autor(self, autor_id: uuid.UUID) -> list[Caderno]:
        return list(
            self.db.scalars(
                select(Caderno)
                .where(
                    Caderno.autor_id == autor_id,
                    Caderno.status == StatusCaderno.ABERTO,
                )
                .order_by(Caderno.aberto_em.desc())
            ).all()
        )

    def get_ultimo_fechado_nao_recebido(
        self, posto_id: uuid.UUID, excluir_autor_id: uuid.UUID
    ) -> Caderno | None:
        return self.db.scalar(
            select(Caderno)
            .where(
                Caderno.posto_id == posto_id,
                Caderno.status == StatusCaderno.FECHADO,
                Caderno.recebido_em.is_(None),
                Caderno.autor_id != excluir_autor_id,
            )
            .order_by(Caderno.fechado_em.desc())
            .limit(1)
        )

    def get_caderno_anterior_fechado(self, caderno: Caderno) -> Caderno | None:
        ref_time = caderno.fechado_em or caderno.aberto_em
        return self.db.scalar(
            select(Caderno)
            .where(
                Caderno.posto_id == caderno.posto_id,
                Caderno.status == StatusCaderno.FECHADO,
                Caderno.id != caderno.id,
                Caderno.fechado_em.is_not(None),
                Caderno.fechado_em <= ref_time,
            )
            .order_by(Caderno.fechado_em.desc(), Caderno.criado_em.desc())
            .limit(1)
        )

    def list_filtered(
        self,
        *,
        posto_id: uuid.UUID | None = None,
        autor_id: uuid.UUID | None = None,
        status: StatusCaderno | None = None,
        data_inicio: datetime | None = None,
        data_fim: datetime | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Caderno], int]:
        stmt = select(Caderno)
        if posto_id is not None:
            stmt = stmt.where(Caderno.posto_id == posto_id)
        if autor_id is not None:
            stmt = stmt.where(Caderno.autor_id == autor_id)
        if status is not None:
            stmt = stmt.where(Caderno.status == status)
        if data_inicio is not None:
            stmt = stmt.where(Caderno.aberto_em >= data_inicio)
        if data_fim is not None:
            stmt = stmt.where(Caderno.aberto_em <= data_fim)

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(desc(Caderno.aberto_em), desc(Caderno.criado_em))
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).all()
        )
        return items, total

    def list_timeline_posto(
        self, posto_id: uuid.UUID, page: int = 1, page_size: int = 30
    ) -> tuple[list[Caderno], int]:
        return self.list_filtered(posto_id=posto_id, page=page, page_size=page_size)

    def add(self, caderno: Caderno) -> Caderno:
        self.db.add(caderno)
        self.db.flush()
        return caderno
