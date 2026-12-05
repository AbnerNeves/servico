import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_supervisor
from app.models.enums import StatusPendencia
from app.models.usuario import Usuario
from app.schemas.pendencia import (
    PendenciaComentarioRequest,
    PendenciaCreate,
    PendenciaEventoOut,
    PendenciaFinalizarRequest,
    PendenciaOut,
    PendenciaTransferirRequest,
    PendenciaUpdate,
)
from app.services.pendencia_service import PendenciaService

router = APIRouter(tags=["Pendências"])


@router.get("/postos/{posto_id}/pendencias", response_model=list[PendenciaOut])
def listar_pendencias_do_posto(
    posto_id: uuid.UUID,
    status: StatusPendencia | None = None,
    _usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PendenciaOut]:
    items = PendenciaService(db).listar_por_posto(posto_id, status=status)
    return [PendenciaOut.model_validate(p) for p in items]


@router.post("/postos/{posto_id}/pendencias", response_model=PendenciaOut, status_code=201)
def criar_pendencia(
    posto_id: uuid.UUID,
    payload: PendenciaCreate,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PendenciaOut:
    pendencia = PendenciaService(db).criar(posto_id, payload, usuario)
    return PendenciaOut.model_validate(pendencia)


@router.patch("/pendencias/{pendencia_id}", response_model=PendenciaOut)
def atualizar_pendencia(
    pendencia_id: uuid.UUID,
    payload: PendenciaUpdate,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PendenciaOut:
    pendencia = PendenciaService(db).atualizar(pendencia_id, payload, usuario)
    return PendenciaOut.model_validate(pendencia)


@router.post("/pendencias/{pendencia_id}/comentar", response_model=PendenciaEventoOut, status_code=201)
def comentar_pendencia(
    pendencia_id: uuid.UUID,
    payload: PendenciaComentarioRequest,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PendenciaEventoOut:
    evento = PendenciaService(db).comentar(pendencia_id, payload.comentario, usuario)
    return PendenciaEventoOut.model_validate(evento)


@router.post("/pendencias/{pendencia_id}/concluir", response_model=PendenciaOut)
def concluir_pendencia(
    pendencia_id: uuid.UUID,
    payload: PendenciaFinalizarRequest | None = None,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PendenciaOut:
    comentario = payload.comentario if payload else None
    pendencia = PendenciaService(db).concluir(pendencia_id, comentario, usuario)
    return PendenciaOut.model_validate(pendencia)


@router.post("/pendencias/{pendencia_id}/cancelar", response_model=PendenciaOut)
def cancelar_pendencia(
    pendencia_id: uuid.UUID,
    payload: PendenciaFinalizarRequest | None = None,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PendenciaOut:
    comentario = payload.comentario if payload else None
    pendencia = PendenciaService(db).cancelar(pendencia_id, comentario, usuario)
    return PendenciaOut.model_validate(pendencia)


@router.post("/pendencias/{pendencia_id}/transferir", response_model=PendenciaOut)
def transferir_pendencia(
    pendencia_id: uuid.UUID,
    payload: PendenciaTransferirRequest,
    supervisor: Usuario = Depends(require_supervisor),
    db: Session = Depends(get_db),
) -> PendenciaOut:
    pendencia = PendenciaService(db).transferir(
        pendencia_id,
        novo_posto_id=payload.novo_posto_id,
        motivo=payload.motivo,
        supervisor=supervisor,
    )
    return PendenciaOut.model_validate(pendencia)


@router.get("/pendencias/{pendencia_id}/eventos", response_model=list[PendenciaEventoOut])
def listar_eventos_pendencia(
    pendencia_id: uuid.UUID,
    _usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PendenciaEventoOut]:
    eventos = PendenciaService(db).listar_eventos(pendencia_id)
    return [PendenciaEventoOut.model_validate(e) for e in eventos]
