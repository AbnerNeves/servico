from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import DateTime, Enum, ForeignKey, Index, Text, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.security import utc_now
from app.models.base import Base, JSONType, TimestampMixin
from app.models.enums import StatusCaderno


class Caderno(TimestampMixin, Base):
    __tablename__ = "cadernos"
    __table_args__ = (
        Index(
            "uq_cadernos_posto_aberto",
            "posto_id",
            unique=True,
            postgresql_where=text("status = 'ABERTO'"),
            sqlite_where=text("status = 'ABERTO'"),
        ),
        Index("ix_cadernos_posto_fechado_em", "posto_id", "fechado_em"),
    )

    posto_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("postos.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    autor_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    status: Mapped[StatusCaderno] = mapped_column(
        Enum(StatusCaderno, name="status_caderno", native_enum=False, length=20),
        nullable=False,
        default=StatusCaderno.ABERTO,
        index=True,
    )
    aberto_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    fechado_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fechado_por: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=True,
    )
    resumo_fechamento: Mapped[str | None] = mapped_column(Text, nullable=True)
    recebido_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    recebido_por: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=True,
    )
    pendencias_snapshot: Mapped[list[dict[str, Any]] | None] = mapped_column(
        JSONType,
        nullable=True,
    )

    posto = relationship("Posto", foreign_keys=[posto_id], lazy="joined")
    autor = relationship("Usuario", foreign_keys=[autor_id], lazy="joined")
    usuario_fechamento = relationship("Usuario", foreign_keys=[fechado_por], lazy="joined")
    usuario_recebimento = relationship("Usuario", foreign_keys=[recebido_por], lazy="joined")
