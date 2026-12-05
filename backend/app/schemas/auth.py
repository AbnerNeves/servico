from datetime import datetime
import uuid

from pydantic import BaseModel, Field

from app.models.enums import PerfilUsuario
from app.schemas.common import ORMBase, PostoResumo


class LoginRequest(BaseModel):
    login: str = Field(min_length=1, max_length=64)
    senha: str = Field(min_length=1, max_length=128)


class TrocarSenhaRequest(BaseModel):
    senha_atual: str = Field(min_length=1, max_length=128)
    nova_senha: str = Field(min_length=8, max_length=128)


class AuthMeResponse(ORMBase):
    id: uuid.UUID
    login: str
    nome: str
    perfil: PerfilUsuario
    posto_id: uuid.UUID | None
    posto: PostoResumo | None
    ativo: bool
    deve_trocar_senha: bool
    criado_em: datetime
