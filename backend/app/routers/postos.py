import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_supervisor
from app.models.usuario import Usuario
from app.schemas.caderno import CadernoListItem
from app.schemas.common import PaginatedResponse
from app.schemas.posto import PostoCreate, PostoOut, PostoUpdate
from app.services.caderno_service import CadernoService
from app.services.posto_service import PostoService

router = APIRouter(prefix="/postos", tags=["Postos"])


@router.get("", response_model=list[PostoOut])
def listar_postos(
    apenas_ativos: bool | None = None,
    _usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PostoOut]:
    return PostoService(db).listar(apenas_ativos=apenas_ativos)


@router.get("/{posto_id}", response_model=PostoOut)
def obter_posto(
    posto_id: uuid.UUID,
    _usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PostoOut:
    return PostoService(db).obter(posto_id)


@router.post("", response_model=PostoOut, status_code=201)
def criar_posto(
    payload: PostoCreate,
    supervisor: Usuario = Depends(require_supervisor),
    db: Session = Depends(get_db),
) -> PostoOut:
    return PostoService(db).criar(payload, supervisor)


@router.patch("/{posto_id}", response_model=PostoOut)
def atualizar_posto(
    posto_id: uuid.UUID,
    payload: PostoUpdate,
    supervisor: Usuario = Depends(require_supervisor),
    db: Session = Depends(get_db),
) -> PostoOut:
    return PostoService(db).atualizar(posto_id, payload, supervisor)


@router.get("/{posto_id}/cadernos", response_model=PaginatedResponse[CadernoListItem])
def listar_cadernos_do_posto(
    posto_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    _usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CadernoListItem]:
    items, total = CadernoService(db).listar_timeline_posto(
        posto_id,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[CadernoListItem.model_validate(c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
    )
