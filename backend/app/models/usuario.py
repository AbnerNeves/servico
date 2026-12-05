from datetime import datetime
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin
from app.models.enums import PerfilUsuario


class Usuario(TimestampMixin, Base):
    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint(
            "(perfil = 'SUPERVISOR') OR (posto_id IS NOT NULL)",
            name="ck_usuarios_empregado_posto",
        ),
    )

    login: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    nome: Mapped[str] = mapped_column(String(150), nullable=False)
    senha_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    perfil: Mapped[PerfilUsuario] = mapped_column(
        Enum(PerfilUsuario, name="perfil_usuario", native_enum=False, length=20),
        nullable=False,
        default=PerfilUsuario.EMPREGADO,
    )
    posto_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("postos.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    deve_trocar_senha: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    tentativas_falhas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    bloqueado_ate: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    posto = relationship("Posto", lazy="joined")
