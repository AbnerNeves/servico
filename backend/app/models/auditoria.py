from typing import Any
import uuid

from sqlalchemy import ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, JSONType, TimestampMixin


class Auditoria(TimestampMixin, Base):
    __tablename__ = "auditoria"
    __table_args__ = (
        Index("ix_auditoria_entidade_id", "entidade", "entidade_id"),
        Index("ix_auditoria_criado_em", "criado_em"),
    )

    usuario_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    acao: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entidade: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entidade_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    motivo: Mapped[str | None] = mapped_column(Text, nullable=True)
    dados_antes: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    dados_depois: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)

    usuario = relationship("Usuario", foreign_keys=[usuario_id], lazy="joined")
