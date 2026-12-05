import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.usuario import Usuario
from app.schemas.apontamento import (
    ApontamentoCancelarRequest,
    ApontamentoCreate,
    ApontamentoOut,
    ApontamentoParaPendenciaRequest,
    ApontamentoUpdate,
)
from app.schemas.pendencia import PendenciaOut
from app.services.apontamento_service import ApontamentoService

router = APIRouter(tags=["Apontamentos"])


@router.get("/cadernos/{caderno_id}/apontamentos", response_model=list[ApontamentoOut])
def listar_apontamentos(
    caderno_id: uuid.UUID,
    _usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ApontamentoOut]:
    items = ApontamentoService(db).listar_por_caderno(caderno_id)
    return [ApontamentoOut.model_validate(a) for a in items]


@router.post("/cadernos/{caderno_id}/apontamentos", response_model=ApontamentoOut, status_code=201)
def criar_apontamento(
    caderno_id: uuid.UUID,
    payload: ApontamentoCreate,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApontamentoOut:
    apontamento = ApontamentoService(db).criar(caderno_id, payload, usuario)
    return ApontamentoOut.model_validate(apontamento)


@router.patch("/apontamentos/{apontamento_id}", response_model=ApontamentoOut)
def atualizar_apontamento(
    apontamento_id: uuid.UUID,
    payload: ApontamentoUpdate,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApontamentoOut:
    apontamento = ApontamentoService(db).atualizar(apontamento_id, payload, usuario)
    return ApontamentoOut.model_validate(apontamento)


@router.post("/apontamentos/{apontamento_id}/cancelar", response_model=ApontamentoOut)
def cancelar_apontamento(
    apontamento_id: uuid.UUID,
    payload: ApontamentoCancelarRequest | None = None,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ApontamentoOut:
    motivo = payload.motivo if payload else None
    apontamento = ApontamentoService(db).cancelar(apontamento_id, motivo, usuario)
    return ApontamentoOut.model_validate(apontamento)


@router.post(
    "/apontamentos/{apontamento_id}/transformar-em-pendencia",
    response_model=PendenciaOut,
    status_code=201,
)
def transformar_apontamento_em_pendencia(
    apontamento_id: uuid.UUID,
    payload: ApontamentoParaPendenciaRequest,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PendenciaOut:
    pendencia = ApontamentoService(db).transformar_em_pendencia(
        apontamento_id,
        payload,
        usuario,
    )
    return PendenciaOut.model_validate(pendencia)
