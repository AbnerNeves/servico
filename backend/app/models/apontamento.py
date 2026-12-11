from datetime import datetime
import uuid

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.security import utc_now
from app.models.base import Base, TimestampMixin
from app.models.enums import CategoriaApontamento, StatusApontamento


class Apontamento(TimestampMixin, Base):
    __tablename__ = "apontamentos"

    caderno_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("cadernos.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    autor_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    categoria: Mapped[CategoriaApontamento] = mapped_column(
        Enum(CategoriaApontamento, name="categoria_apontamento", native_enum=False, length=20),
        nullable=False,
    )
    descricao: Mapped[str] = mapped_column(Text, nullable=False)
    link: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    ocorrido_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    registrado_em: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
    )
    status: Mapped[StatusApontamento] = mapped_column(
        Enum(StatusApontamento, name="status_apontamento", native_enum=False, length=20),
        nullable=False,
        default=StatusApontamento.ATIVO,
    )

    autor = relationship("Usuario", foreign_keys=[autor_id], lazy="joined")
