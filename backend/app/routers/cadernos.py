from datetime import datetime
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_supervisor
from app.models.enums import StatusCaderno
from app.models.usuario import Usuario
from app.repositories.caderno_repo import CadernoRepository
from app.schemas.caderno import (
    CadernoAbrirRequest,
    CadernoDetailOut,
    CadernoFecharRequest,
    CadernoListItem,
    CadernoReabrirRequest,
    CadernoRedirecionarRequest,
    CadernoUpdateRequest,
)
from app.schemas.common import PaginatedResponse
from app.services.caderno_service import CadernoService

router = APIRouter(prefix="/cadernos", tags=["Cadernos"])


@router.post("", response_model=CadernoDetailOut, status_code=201)
def abrir_caderno(
    payload: CadernoAbrirRequest | None = None,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CadernoDetailOut:
    posto_id = payload.posto_id if payload else None
    return CadernoService(db).abrir(usuario, posto_id=posto_id)


@router.get("/meus-abertos", response_model=list[CadernoListItem])
def listar_meus_cadernos_abertos(
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[CadernoListItem]:
    items = CadernoRepository(db).list_abertos_do_autor(usuario.id)
    return [CadernoListItem.model_validate(c) for c in items]


@router.get("", response_model=PaginatedResponse[CadernoListItem])
def listar_cadernos(
    posto_id: uuid.UUID | None = None,
    autor_id: uuid.UUID | None = None,
    status: StatusCaderno | None = None,
    data_inicio: datetime | None = None,
    data_fim: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CadernoListItem]:
    items, total = CadernoService(db).listar(
        posto_id=posto_id,
        autor_id=autor_id,
        status=status,
        data_inicio=data_inicio,
        data_fim=data_fim,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[CadernoListItem.model_validate(c) for c in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{caderno_id}", response_model=CadernoDetailOut)
def obter_caderno(
    caderno_id: uuid.UUID,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CadernoDetailOut:
    return CadernoService(db).obter(caderno_id, usuario)


@router.patch("/{caderno_id}", response_model=CadernoDetailOut)
def atualizar_caderno(
    caderno_id: uuid.UUID,
    payload: CadernoUpdateRequest,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CadernoDetailOut:
    return CadernoService(db).atualizar(caderno_id, payload, usuario)


@router.post("/{caderno_id}/fechar", response_model=CadernoDetailOut)
def fechar_caderno(
    caderno_id: uuid.UUID,
    payload: CadernoFecharRequest,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CadernoDetailOut:
    return CadernoService(db).fechar(caderno_id, payload.resumo_fechamento, usuario)


@router.post("/{caderno_id}/receber", response_model=CadernoDetailOut)
def receber_caderno(
    caderno_id: uuid.UUID,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CadernoDetailOut:
    return CadernoService(db).receber(caderno_id, usuario)


@router.post("/{caderno_id}/redirecionar", response_model=CadernoDetailOut)
def redirecionar_caderno(
    caderno_id: uuid.UUID,
    payload: CadernoRedirecionarRequest,
    supervisor: Usuario = Depends(require_supervisor),
    db: Session = Depends(get_db),
) -> CadernoDetailOut:
    return CadernoService(db).redirecionar(
        caderno_id,
        novo_posto_id=payload.novo_posto_id,
        motivo=payload.motivo,
        supervisor=supervisor,
    )


@router.post("/{caderno_id}/reabrir", response_model=CadernoDetailOut)
def reabrir_caderno(
    caderno_id: uuid.UUID,
    payload: CadernoReabrirRequest,
    supervisor: Usuario = Depends(require_supervisor),
    db: Session = Depends(get_db),
) -> CadernoDetailOut:
    return CadernoService(db).reabrir(caderno_id, payload.motivo, supervisor)
