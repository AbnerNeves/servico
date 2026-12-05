import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import ensure_utc, utc_now
from app.models.enums import (
    PerfilUsuario,
    PrioridadePendencia,
    StatusPendencia,
    TipoEventoPendencia,
    TipoNotificacao,
)
from app.models.pendencia import Pendencia, PendenciaEvento
from app.models.usuario import Usuario
from app.repositories.caderno_repo import CadernoRepository
from app.repositories.pendencia_repo import PendenciaRepository
from app.repositories.posto_repo import PostoRepository
from app.schemas.pendencia import PendenciaCreate, PendenciaUpdate
from app.services.auditoria_service import AuditoriaService
from app.services.notificacao_service import NotificacaoService


class PendenciaService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = PendenciaRepository(db)
        self.posto_repo = PostoRepository(db)
        self.caderno_repo = CadernoRepository(db)
        self.auditoria = AuditoriaService(db)
        self.notificacao = NotificacaoService(db)

    def _assert_can_mutate(self, posto_id: uuid.UUID, usuario: Usuario) -> None:
        if usuario.perfil == PerfilUsuario.SUPERVISOR:
            return
        if usuario.posto_id != posto_id:
            raise AppError(
                status_code=403,
                codigo="ACESSO_NEGADO",
                mensagem="Somente usuários deste posto ou um Supervisor podem alterar suas pendências.",
            )

    def _get_or_404(self, pendencia_id: uuid.UUID) -> Pendencia:
        pendencia = self.repo.get_by_id(pendencia_id)
        if pendencia is None:
            raise AppError(
                status_code=404,
                codigo="PENDENCIA_NAO_ENCONTRADA",
                mensagem="Pendência não encontrada.",
            )
        return pendencia

    def listar_por_posto(
        self,
        posto_id: uuid.UUID,
        *,
        status: StatusPendencia | None = None,
    ) -> list[Pendencia]:
        posto = self.posto_repo.get_by_id(posto_id)
        if posto is None:
            raise AppError(
                status_code=404,
                codigo="POSTO_NAO_ENCONTRADO",
                mensagem="Posto não encontrado.",
            )
        return self.repo.list_by_posto(posto_id, status=status)

    def listar_eventos(self, pendencia_id: uuid.UUID) -> list[PendenciaEvento]:
        self._get_or_404(pendencia_id)
        return self.repo.list_eventos(pendencia_id)

    def criar(
        self,
        posto_id: uuid.UUID,
        data: PendenciaCreate,
        usuario: Usuario,
    ) -> Pendencia:
        posto = self.posto_repo.get_by_id(posto_id)
        if posto is None:
            raise AppError(
                status_code=404,
                codigo="POSTO_NAO_ENCONTRADO",
                mensagem="Posto não encontrado.",
            )
        if not posto.ativo:
            raise AppError(
                status_code=422,
                codigo="POSTO_INATIVO",
                mensagem="Não é possível criar pendência em um posto inativo.",
            )

        self._assert_can_mutate(posto.id, usuario)
        prazo_utc = ensure_utc(data.prazo)

        try:
            pendencia = Pendencia(
                posto_id=posto.id,
                titulo=data.titulo.strip(),
                descricao=data.descricao.strip(),
                prioridade=data.prioridade,
                prazo=prazo_utc,
                status=StatusPendencia.PENDENTE,
                criado_por=usuario.id,
            )
            self.repo.add(pendencia)

            self.repo.add_evento(
                PendenciaEvento(
                    pendencia_id=pendencia.id,
                    usuario_id=usuario.id,
                    tipo=TipoEventoPendencia.CRIADA,
                    dados={
                        "titulo": pendencia.titulo,
                        "prioridade": pendencia.prioridade.value,
                        "prazo": prazo_utc.isoformat() if prazo_utc else None,
                    },
                )
            )

            if pendencia.prioridade == PrioridadePendencia.CRITICA:
                self.notificacao.notificar_posto(
                    posto_id=posto.id,
                    tipo=TipoNotificacao.PENDENCIA_CRITICA,
                    titulo=f"Pendência CRÍTICA em {posto.nome}",
                    mensagem=f"{usuario.nome} registrou a pendência crítica: {pendencia.titulo}",
                    referencia_tipo="posto",
                    referencia_id=posto.id,
                    excluir_usuario_id=usuario.id,
                )

            if usuario.perfil == PerfilUsuario.SUPERVISOR:
                self.auditoria.registrar(
                    usuario_id=usuario.id,
                    acao="CRIAR_PENDENCIA",
                    entidade="pendencia",
                    entidade_id=pendencia.id,
                    dados_depois={
                        "posto_id": str(posto.id),
                        "titulo": pendencia.titulo,
                        "prioridade": pendencia.prioridade.value,
                    },
                )

            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(pendencia)
        return pendencia

    def atualizar(
        self,
        pendencia_id: uuid.UUID,
        data: PendenciaUpdate,
        usuario: Usuario,
    ) -> Pendencia:
        pendencia = self._get_or_404(pendencia_id)
        self._assert_can_mutate(pendencia.posto_id, usuario)

        if pendencia.status != StatusPendencia.PENDENTE:
            raise AppError(
                status_code=409,
                codigo="PENDENCIA_JA_FINALIZADA",
                mensagem="Não é possível alterar uma pendência concluída ou cancelada.",
            )

        antes = {
            "titulo": pendencia.titulo,
            "descricao": pendencia.descricao,
            "prioridade": pendencia.prioridade.value,
            "prazo": ensure_utc(pendencia.prazo).isoformat() if pendencia.prazo else None,
        }
        prioridade_anterior = pendencia.prioridade

        if data.titulo is not None:
            pendencia.titulo = data.titulo.strip()
        if data.descricao is not None:
            pendencia.descricao = data.descricao.strip()
        if data.prioridade is not None:
            pendencia.prioridade = data.prioridade
        if data.limpar_prazo:
            pendencia.prazo = None
        elif data.prazo is not None:
            pendencia.prazo = ensure_utc(data.prazo)

        depois = {
            "titulo": pendencia.titulo,
            "descricao": pendencia.descricao,
            "prioridade": pendencia.prioridade.value,
            "prazo": ensure_utc(pendencia.prazo).isoformat() if pendencia.prazo else None,
        }

        try:
            self.repo.add_evento(
                PendenciaEvento(
                    pendencia_id=pendencia.id,
                    usuario_id=usuario.id,
                    tipo=TipoEventoPendencia.ATUALIZADA,
                    dados={"antes": antes, "depois": depois},
                )
            )
            if (
                prioridade_anterior != PrioridadePendencia.CRITICA
                and pendencia.prioridade == PrioridadePendencia.CRITICA
            ):
                self.notificacao.notificar_posto(
                    posto_id=pendencia.posto_id,
                    tipo=TipoNotificacao.PENDENCIA_CRITICA,
                    titulo=f"Pendência elevada para CRÍTICA em {pendencia.posto.nome}",
                    mensagem=f"{usuario.nome} elevou a prioridade para CRÍTICA: {pendencia.titulo}",
                    referencia_tipo="posto",
                    referencia_id=pendencia.posto_id,
                    excluir_usuario_id=usuario.id,
                )

            if usuario.perfil == PerfilUsuario.SUPERVISOR and pendencia.criado_por != usuario.id:
                self.auditoria.registrar(
                    usuario_id=usuario.id,
                    acao="ATUALIZAR_PENDENCIA_TERCEIRO",
                    entidade="pendencia",
                    entidade_id=pendencia.id,
                    dados_antes=antes,
                    dados_depois=depois,
                )

            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(pendencia)
        return pendencia

    def comentar(
        self,
        pendencia_id: uuid.UUID,
        comentario: str,
        usuario: Usuario,
    ) -> PendenciaEvento:
        pendencia = self._get_or_404(pendencia_id)
        self._assert_can_mutate(pendencia.posto_id, usuario)

        try:
            evento = self.repo.add_evento(
                PendenciaEvento(
                    pendencia_id=pendencia.id,
                    usuario_id=usuario.id,
                    tipo=TipoEventoPendencia.COMENTADA,
                    comentario=comentario.strip(),
                )
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(evento)
        return evento

    def concluir(
        self,
        pendencia_id: uuid.UUID,
        comentario: str | None,
        usuario: Usuario,
    ) -> Pendencia:
        pendencia = self._get_or_404(pendencia_id)
        self._assert_can_mutate(pendencia.posto_id, usuario)

        if pendencia.status != StatusPendencia.PENDENTE:
            raise AppError(
                status_code=409,
                codigo="PENDENCIA_JA_FINALIZADA",
                mensagem="Esta pendência já foi concluída ou cancelada.",
            )

        now = utc_now()
        # RN-03: vincular caderno aberto do autor no momento no mesmo posto, se houver
        caderno_aberto = self.caderno_repo.get_aberto_do_autor_no_posto(
            pendencia.posto_id, usuario.id
        )

        antes = {"status": pendencia.status.value}
        try:
            pendencia.status = StatusPendencia.CONCLUIDO
            pendencia.concluido_em = now
            pendencia.concluido_por = usuario.id
            pendencia.concluido_caderno_id = caderno_aberto.id if caderno_aberto else None

            self.repo.add_evento(
                PendenciaEvento(
                    pendencia_id=pendencia.id,
                    usuario_id=usuario.id,
                    tipo=TipoEventoPendencia.CONCLUIDA,
                    comentario=comentario.strip() if comentario else None,
                    dados={
                        "concluido_caderno_id": str(pendencia.concluido_caderno_id)
                        if pendencia.concluido_caderno_id
                        else None
                    },
                )
            )
            if usuario.perfil == PerfilUsuario.SUPERVISOR and pendencia.criado_por != usuario.id:
                self.auditoria.registrar(
                    usuario_id=usuario.id,
                    acao="CONCLUIR_PENDENCIA_TERCEIRO",
                    entidade="pendencia",
                    entidade_id=pendencia.id,
                    motivo=comentario,
                    dados_antes=antes,
                    dados_depois={
                        "status": StatusPendencia.CONCLUIDO.value,
                        "concluido_caderno_id": str(pendencia.concluido_caderno_id)
                        if pendencia.concluido_caderno_id
                        else None,
                    },
                )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(pendencia)
        return pendencia

    def cancelar(
        self,
        pendencia_id: uuid.UUID,
        comentario: str | None,
        usuario: Usuario,
    ) -> Pendencia:
        pendencia = self._get_or_404(pendencia_id)
        self._assert_can_mutate(pendencia.posto_id, usuario)

        if pendencia.status != StatusPendencia.PENDENTE:
            raise AppError(
                status_code=409,
                codigo="PENDENCIA_JA_FINALIZADA",
                mensagem="Esta pendência já foi concluída ou cancelada.",
            )

        antes = {"status": pendencia.status.value}
        try:
            pendencia.status = StatusPendencia.CANCELADO
            self.repo.add_evento(
                PendenciaEvento(
                    pendencia_id=pendencia.id,
                    usuario_id=usuario.id,
                    tipo=TipoEventoPendencia.CANCELADA,
                    comentario=comentario.strip() if comentario else None,
                )
            )
            if usuario.perfil == PerfilUsuario.SUPERVISOR and pendencia.criado_por != usuario.id:
                self.auditoria.registrar(
                    usuario_id=usuario.id,
                    acao="CANCELAR_PENDENCIA_TERCEIRO",
                    entidade="pendencia",
                    entidade_id=pendencia.id,
                    motivo=comentario,
                    dados_antes=antes,
                    dados_depois={"status": StatusPendencia.CANCELADO.value},
                )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(pendencia)
        return pendencia

    def transferir(
        self,
        pendencia_id: uuid.UUID,
        novo_posto_id: uuid.UUID,
        motivo: str,
        supervisor: Usuario,
    ) -> Pendencia:
        pendencia = self._get_or_404(pendencia_id)

        if pendencia.status != StatusPendencia.PENDENTE:
            raise AppError(
                status_code=409,
                codigo="PENDENCIA_JA_FINALIZADA",
                mensagem="Somente pendências em aberto podem ser transferidas.",
            )

        motivo_limpo = motivo.strip()
        if len(motivo_limpo) < 10:
            raise AppError(
                status_code=422,
                codigo="MOTIVO_OBRIGATORIO",
                mensagem="É obrigatório informar um motivo com no mínimo 10 caracteres.",
            )

        if novo_posto_id == pendencia.posto_id:
            raise AppError(
                status_code=422,
                codigo="TRANSFERENCIA_MESMO_POSTO",
                mensagem="Selecione um posto de destino diferente do atual.",
            )

        novo_posto = self.posto_repo.get_by_id(novo_posto_id)
        if novo_posto is None:
            raise AppError(
                status_code=404,
                codigo="POSTO_NAO_ENCONTRADO",
                mensagem="Posto de destino não encontrado.",
            )
        if not novo_posto.ativo:
            raise AppError(
                status_code=422,
                codigo="POSTO_INATIVO",
                mensagem="Não é possível transferir pendência para um posto inativo.",
            )

        posto_anterior_id = pendencia.posto_id
        posto_anterior_nome = pendencia.posto.nome if pendencia.posto else ""

        try:
            pendencia.posto_id = novo_posto.id
            self.repo.add_evento(
                PendenciaEvento(
                    pendencia_id=pendencia.id,
                    usuario_id=supervisor.id,
                    tipo=TipoEventoPendencia.TRANSFERIDA,
                    comentario=motivo_limpo,
                    dados={
                        "posto_anterior_id": str(posto_anterior_id),
                        "posto_anterior_nome": posto_anterior_nome,
                        "posto_novo_id": str(novo_posto.id),
                        "posto_novo_nome": novo_posto.nome,
                    },
                )
            )
            self.auditoria.registrar(
                usuario_id=supervisor.id,
                acao="TRANSFERIR_PENDENCIA",
                entidade="pendencia",
                entidade_id=pendencia.id,
                motivo=motivo_limpo,
                dados_antes={
                    "posto_id": str(posto_anterior_id),
                    "posto_nome": posto_anterior_nome,
                },
                dados_depois={
                    "posto_id": str(novo_posto.id),
                    "posto_nome": novo_posto.nome,
                },
            )
            self.notificacao.notificar_posto(
                posto_id=novo_posto.id,
                tipo=TipoNotificacao.PENDENCIA_TRANSFERIDA,
                titulo=f"Pendência transferida para {novo_posto.nome}",
                mensagem=f"{supervisor.nome} transferiu a pendência '{pendencia.titulo}' de {posto_anterior_nome} para {novo_posto.nome}.",
                referencia_tipo="posto",
                referencia_id=novo_posto.id,
                excluir_usuario_id=supervisor.id,
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(pendencia)
        return pendencia
