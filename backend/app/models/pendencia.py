from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import DateTime, Enum, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, JSONType, TimestampMixin
from app.models.enums import PrioridadePendencia, StatusPendencia, TipoEventoPendencia


class Pendencia(TimestampMixin, Base):
    __tablename__ = "pendencias"
    __table_args__ = (
        Index("ix_pendencias_posto_status", "posto_id", "status"),
    )

    posto_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("postos.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    titulo: Mapped[str] = mapped_column(String(200), nullable=False)
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    prioridade: Mapped[PrioridadePendencia] = mapped_column(
        Enum(PrioridadePendencia, name="prioridade_pendencia", native_enum=False, length=20),
        nullable=False,
        default=PrioridadePendencia.MEDIA,
    )
    prazo: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[StatusPendencia] = mapped_column(
        Enum(StatusPendencia, name="status_pendencia", native_enum=False, length=20),
        nullable=False,
        default=StatusPendencia.PENDENTE,
        index=True,
    )
    criado_por: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    concluido_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    concluido_por: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=True,
    )
    concluido_caderno_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("cadernos.id", ondelete="RESTRICT"),
        nullable=True,
    )
    origem_apontamento_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("apontamentos.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    posto = relationship("Posto", foreign_keys=[posto_id], lazy="joined")
    criador = relationship("Usuario", foreign_keys=[criado_por], lazy="joined")
    concluidor = relationship("Usuario", foreign_keys=[concluido_por], lazy="joined")


class PendenciaEvento(TimestampMixin, Base):
    __tablename__ = "pendencia_eventos"

    pendencia_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("pendencias.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
    )
    tipo: Mapped[TipoEventoPendencia] = mapped_column(
        Enum(TipoEventoPendencia, name="tipo_evento_pendencia", native_enum=False, length=20),
        nullable=False,
    )
    comentario: Mapped[str | None] = mapped_column(Text, nullable=True)
    dados: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)

    usuario = relationship("Usuario", foreign_keys=[usuario_id], lazy="joined")
