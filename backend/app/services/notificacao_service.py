import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import utc_now
from app.models.enums import TipoNotificacao
from app.models.notificacao import Notificacao
from app.models.usuario import Usuario
from app.repositories.notificacao_repo import NotificacaoRepository
from app.repositories.usuario_repo import UsuarioRepository


class NotificacaoService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = NotificacaoRepository(db)
        self.usuario_repo = UsuarioRepository(db)

    def notificar_usuario(
        self,
        *,
        usuario_id: uuid.UUID,
        tipo: TipoNotificacao,
        titulo: str,
        mensagem: str,
        referencia_tipo: str | None = None,
        referencia_id: uuid.UUID | None = None,
    ) -> Notificacao:
        notif = Notificacao(
            usuario_id=usuario_id,
            tipo=tipo,
            titulo=titulo,
            mensagem=mensagem,
            referencia_tipo=referencia_tipo,
            referencia_id=referencia_id,
        )
        return self.repo.add(notif)

    def notificar_posto(
        self,
        *,
        posto_id: uuid.UUID,
        tipo: TipoNotificacao,
        titulo: str,
        mensagem: str,
        referencia_tipo: str | None = None,
        referencia_id: uuid.UUID | None = None,
        excluir_usuario_id: uuid.UUID | None = None,
    ) -> list[Notificacao]:
        destinatarios = self.usuario_repo.list_ativos_do_posto(
            posto_id,
            excluir_usuario_id=excluir_usuario_id,
        )
        criadas: list[Notificacao] = []
        for dest in destinatarios:
            criadas.append(
                self.notificar_usuario(
                    usuario_id=dest.id,
                    tipo=tipo,
                    titulo=titulo,
                    mensagem=mensagem,
                    referencia_tipo=referencia_tipo,
                    referencia_id=referencia_id,
                )
            )
        return criadas

    def listar(
        self,
        usuario: Usuario,
        *,
        apenas_nao_lidas: bool = False,
        limit: int = 50,
    ) -> tuple[list[Notificacao], int]:
        items = self.repo.list_by_usuario(
            usuario.id,
            apenas_nao_lidas=apenas_nao_lidas,
            limit=limit,
        )
        nao_lidas = self.repo.count_nao_lidas(usuario.id)
        return items, nao_lidas

    def marcar_lida(self, usuario: Usuario, notificacao_id: uuid.UUID) -> Notificacao:
        notif = self.repo.get_by_id(notificacao_id)
        if notif is None or notif.usuario_id != usuario.id:
            raise AppError(
                status_code=404,
                codigo="NOTIFICACAO_NAO_ENCONTRADA",
                mensagem="Notificação não encontrada.",
            )
        if notif.lida_em is None:
            notif.lida_em = utc_now()
            self.db.commit()
            self.db.refresh(notif)
        return notif

    def marcar_todas_lidas(self, usuario: Usuario) -> int:
        updated = self.repo.mark_all_read(usuario.id, utc_now())
        self.db.commit()
        return updated
