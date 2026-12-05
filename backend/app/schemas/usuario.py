from datetime import datetime
import uuid

from pydantic import BaseModel, Field

from app.models.enums import PerfilUsuario
from app.schemas.common import ORMBase, PostoResumo


class UsuarioCreate(BaseModel):
    login: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9._-]+$")
    nome: str = Field(min_length=2, max_length=150)
    senha: str = Field(min_length=8, max_length=128)
    perfil: PerfilUsuario = PerfilUsuario.EMPREGADO
    posto_id: uuid.UUID | None = None


class UsuarioUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=150)
    perfil: PerfilUsuario | None = None
    posto_id: uuid.UUID | None = None


class ResetarSenhaRequest(BaseModel):
    nova_senha: str = Field(min_length=8, max_length=128)


class UsuarioOut(ORMBase):
    id: uuid.UUID
    login: str
    nome: str
    perfil: PerfilUsuario
    posto_id: uuid.UUID | None
    posto: PostoResumo | None
    ativo: bool
    deve_trocar_senha: bool
    tentativas_falhas: int
    bloqueado_ate: datetime | None
    criado_em: datetime
    atualizado_em: datetime
