import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.usuario import Usuario
from app.schemas.common import MensagemResponse
from app.schemas.notificacao import NotificacaoOut, NotificacoesResponse
from app.services.notificacao_service import NotificacaoService

router = APIRouter(prefix="/notificacoes", tags=["Notificações"])


@router.get("", response_model=NotificacoesResponse)
def listar_notificacoes(
    apenas_nao_lidas: bool = False,
    limit: int = Query(default=50, ge=1, le=100),
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificacoesResponse:
    items, nao_lidas = NotificacaoService(db).listar(
        usuario,
        apenas_nao_lidas=apenas_nao_lidas,
        limit=limit,
    )
    return NotificacoesResponse(
        items=[NotificacaoOut.model_validate(n) for n in items],
        nao_lidas_count=nao_lidas,
    )


@router.post("/lidas", response_model=MensagemResponse)
def marcar_todas_lidas(
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MensagemResponse:
    qtd = NotificacaoService(db).marcar_todas_lidas(usuario)
    return MensagemResponse(
        mensagem="Todas as notificações foram marcadas como lidas.",
        detalhes={"atualizadas": qtd},
    )


@router.post("/{notificacao_id}/lida", response_model=NotificacaoOut)
def marcar_notificacao_lida(
    notificacao_id: uuid.UUID,
    usuario: Usuario = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificacaoOut:
    notif = NotificacaoService(db).marcar_lida(usuario, notificacao_id)
    return NotificacaoOut.model_validate(notif)
