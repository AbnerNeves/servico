from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin


class Posto(TimestampMixin, Base):
    __tablename__ = "postos"

    nome: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)
    ativo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
