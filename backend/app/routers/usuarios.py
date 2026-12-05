import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_supervisor
from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario
from app.schemas.common import PaginatedResponse
from app.schemas.usuario import (
    ResetarSenhaRequest,
    UsuarioCreate,
    UsuarioOut,
    UsuarioUpdate,
)
from app.services.usuario_service import UsuarioService

router = APIRouter(prefix="/usuarios", tags=["Usuários"])


@router.get("", response_model=PaginatedResponse[UsuarioOut])
def listar_usuarios(
    posto_id: uuid.UUID | None = None,
    perfil: PerfilUsuario | None = None,
    ativo: bool | None = None,
    busca: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _supervisor: Usuario = Depends(require_supervisor),
    db: Session = Depends(get_db),
) -> PaginatedResponse[UsuarioOut]:
    items, total = UsuarioService(db).listar(
        posto_id=posto_id,
        perfil=perfil,
        ativo=ativo,
        busca=busca,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[UsuarioOut.model_validate(u) for u in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=UsuarioOut, status_code=201)
def criar_usuario(
    payload: UsuarioCreate,
    supervisor: Usuario = Depends(require_supervisor),
    db: Session = Depends(get_db),
) -> UsuarioOut:
    usuario = UsuarioService(db).criar(payload, supervisor)
    return UsuarioOut.model_validate(usuario)


@router.patch("/{usuario_id}", response_model=UsuarioOut)
def atualizar_usuario(
    usuario_id: uuid.UUID,
    payload: UsuarioUpdate,
    supervisor: Usuario = Depends(require_supervisor),
    db: Session = Depends(get_db),
) -> UsuarioOut:
    usuario = UsuarioService(db).atualizar(usuario_id, payload, supervisor)
    return UsuarioOut.model_validate(usuario)


@router.post("/{usuario_id}/resetar-senha", response_model=UsuarioOut)
def resetar_senha_usuario(
    usuario_id: uuid.UUID,
    payload: ResetarSenhaRequest,
    supervisor: Usuario = Depends(require_supervisor),
    db: Session = Depends(get_db),
) -> UsuarioOut:
    usuario = UsuarioService(db).resetar_senha(usuario_id, payload.nova_senha, supervisor)
    return UsuarioOut.model_validate(usuario)


@router.post("/{usuario_id}/desativar", response_model=UsuarioOut)
def desativar_usuario(
    usuario_id: uuid.UUID,
    supervisor: Usuario = Depends(require_supervisor),
    db: Session = Depends(get_db),
) -> UsuarioOut:
    usuario = UsuarioService(db).desativar(usuario_id, supervisor)
    return UsuarioOut.model_validate(usuario)


@router.post("/{usuario_id}/ativar", response_model=UsuarioOut)
def ativar_usuario(
    usuario_id: uuid.UUID,
    supervisor: Usuario = Depends(require_supervisor),
    db: Session = Depends(get_db),
) -> UsuarioOut:
    usuario = UsuarioService(db).ativar(usuario_id, supervisor)
    return UsuarioOut.model_validate(usuario)
