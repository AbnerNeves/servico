from datetime import datetime
import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_supervisor
from app.models.usuario import Usuario
from app.schemas.auditoria import AuditoriaOut
from app.schemas.common import PaginatedResponse
from app.services.auditoria_service import AuditoriaService

router = APIRouter(prefix="/auditoria", tags=["Auditoria"])


@router.get("", response_model=PaginatedResponse[AuditoriaOut])
def listar_auditoria(
    usuario_id: uuid.UUID | None = None,
    acao: str | None = None,
    entidade: str | None = None,
    entidade_id: uuid.UUID | None = None,
    data_inicio: datetime | None = None,
    data_fim: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=30, ge=1, le=100),
    _supervisor: Usuario = Depends(require_supervisor),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AuditoriaOut]:
    items, total = AuditoriaService(db).listar(
        usuario_id=usuario_id,
        acao=acao,
        entidade=entidade,
        entidade_id=entidade_id,
        data_inicio=data_inicio,
        data_fim=data_fim,
        page=page,
        page_size=page_size,
    )
    return PaginatedResponse(
        items=[AuditoriaOut.model_validate(a) for a in items],
        total=total,
        page=page,
        page_size=page_size,
    )
