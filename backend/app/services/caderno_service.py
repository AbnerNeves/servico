from datetime import datetime
from typing import Any
import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import utc_now
from app.models.caderno import Caderno
from app.models.enums import (
    PerfilUsuario,
    StatusCaderno,
    StatusPendencia,
    TipoNotificacao,
)
from app.models.pendencia import Pendencia
from app.models.usuario import Usuario
from app.repositories.apontamento_repo import ApontamentoRepository
from app.repositories.caderno_repo import CadernoRepository
from app.repositories.pendencia_repo import PendenciaRepository
from app.repositories.posto_repo import PostoRepository
from app.schemas.apontamento import ApontamentoOut
from app.schemas.caderno import (
    CadernoAnteriorResumo,
    CadernoDetailOut,
    CadernoListItem,
    CadernoUpdateRequest,
)
from app.schemas.pendencia import PendenciaOut
from app.services.auditoria_service import AuditoriaService
from app.services.notificacao_service import NotificacaoService


def _serialize_pendencia_snapshot(p: Pendencia) -> dict[str, Any]:
    return {
        "id": str(p.id),
        "titulo": p.titulo,
        "descricao": p.descricao,
        "prioridade": p.prioridade.value,
        "prazo": p.prazo.isoformat() if p.prazo else None,
        "status": p.status.value,
        "criado_por": str(p.criado_por),
        "criado_por_nome": p.criador.nome if p.criador else "",
        "criado_em": p.criado_em.isoformat(),
    }


def _validate_motivo(motivo: str | None) -> str:
    limpo = (motivo or "").strip()
    if len(limpo) < 10:
        raise AppError(
            status_code=422,
            codigo="MOTIVO_OBRIGATORIO",
            mensagem="É obrigatório informar um motivo com no mínimo 10 caracteres.",
            detalhes={"min_length": 10},
        )
    return limpo


class CadernoService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CadernoRepository(db)
        self.posto_repo = PostoRepository(db)
        self.apontamento_repo = ApontamentoRepository(db)
        self.pendencia_repo = PendenciaRepository(db)
        self.auditoria = AuditoriaService(db)
        self.notificacao = NotificacaoService(db)

    def _build_conflict_error(self, existing: Caderno, usuario: Usuario) -> AppError:
        eh_proprio = existing.autor_id == usuario.id
        mensagem = (
            "Você já possui um caderno aberto neste posto."
            if eh_proprio
            else "Já existe um caderno aberto neste posto."
        )
        return AppError(
            status_code=409,
            codigo="CADERNO_ABERTO_NO_POSTO",
            mensagem=mensagem,
            detalhes={
                "caderno_id": str(existing.id),
                "autor_id": str(existing.autor_id),
                "autor_nome": existing.autor.nome if existing.autor else "",
                "eh_proprio_autor": eh_proprio,
            },
        )

    def _can_edit(self, caderno: Caderno, usuario: Usuario) -> bool:
        if caderno.status == StatusCaderno.ABERTO:
            return caderno.autor_id == usuario.id or usuario.perfil == PerfilUsuario.SUPERVISOR
        return False

    def _can_receive(self, caderno: Caderno, usuario: Usuario) -> bool:
        if caderno.status != StatusCaderno.FECHADO:
            return False
        if caderno.recebido_em is not None:
            return False
        if caderno.autor_id == usuario.id:
            return False
        return usuario.perfil == PerfilUsuario.SUPERVISOR or usuario.posto_id == caderno.posto_id

    def _to_detail(
        self,
        caderno: Caderno,
        usuario: Usuario,
        *,
        aviso_recebimento: str | None = None,
        caderno_recebido_id: uuid.UUID | None = None,
    ) -> CadernoDetailOut:
        apontamentos = self.apontamento_repo.list_by_caderno(caderno.id)
        pendencias_atuais: list[PendenciaOut] = []
        if caderno.status == StatusCaderno.ABERTO:
            pendencias = self.pendencia_repo.list_by_posto(
                caderno.posto_id,
                status=StatusPendencia.PENDENTE,
            )
            pendencias_atuais = [PendenciaOut.model_validate(p) for p in pendencias]

        anterior = self.repo.get_caderno_anterior_fechado(caderno)
        caderno_anterior = (
            CadernoAnteriorResumo(
                id=anterior.id,
                autor_nome=anterior.autor.nome if anterior.autor else "",
                aberto_em=anterior.aberto_em,
                fechado_em=anterior.fechado_em,
            )
            if anterior
            else None
        )

        base = CadernoListItem.model_validate(caderno).model_dump()
        return CadernoDetailOut(
            **base,
            apontamentos=[ApontamentoOut.model_validate(a) for a in apontamentos],
            pendencias_atuais=pendencias_atuais,
            pendencias_snapshot=caderno.pendencias_snapshot,
            caderno_anterior=caderno_anterior,
            pode_editar=self._can_edit(caderno, usuario),
            pode_receber=self._can_receive(caderno, usuario),
            aviso_recebimento=aviso_recebimento,
            caderno_recebido_id=caderno_recebido_id,
        )

    def abrir(
        self, usuario: Usuario, posto_id: uuid.UUID | None = None
    ) -> CadernoDetailOut:
        if usuario.perfil == PerfilUsuario.EMPREGADO:
            if posto_id is not None and posto_id != usuario.posto_id:
                raise AppError(
                    status_code=403,
                    codigo="ACESSO_NEGADO",
                    mensagem="Empregados só podem abrir caderno no seu próprio posto.",
                )
            target_posto_id = usuario.posto_id
        else:
            if posto_id is None:
                raise AppError(
                    status_code=422,
                    codigo="POSTO_OBRIGATORIO",
                    mensagem="Informe o posto para abrir um caderno.",
                )
            target_posto_id = posto_id

        if target_posto_id is None:
            raise AppError(
                status_code=422,
                codigo="EMPREGADO_SEM_POSTO",
                mensagem="Usuário não está vinculado a nenhum posto.",
            )

        posto = self.posto_repo.get_by_id(target_posto_id)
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
                mensagem="Não é possível abrir caderno em um posto inativo.",
            )

        # RN-02: validação específica por usuário
        aberto_usuario = self.repo.get_aberto_do_autor_no_posto(posto.id, usuario.id)
        if aberto_usuario is not None:
            raise self._build_conflict_error(aberto_usuario, usuario)

        # RN-01: um caderno aberto por posto
        aberto_posto = self.repo.get_aberto_no_posto(posto.id)
        if aberto_posto is not None:
            raise self._build_conflict_error(aberto_posto, usuario)

        now = utc_now()
        aviso_recebimento: str | None = None
        caderno_recebido_id: uuid.UUID | None = None

        try:
            # RN-11: ciência automática do caderno fechado anterior ainda não recebido
            nao_recebido = self.repo.get_ultimo_fechado_nao_recebido(posto.id, usuario.id)
            if nao_recebido is not None:
                nao_recebido.recebido_em = now
                nao_recebido.recebido_por = usuario.id
                autor_anterior_nome = nao_recebido.autor.nome if nao_recebido.autor else ""
                aviso_recebimento = f"Você assumiu o serviço do caderno de {autor_anterior_nome}"
                caderno_recebido_id = nao_recebido.id

            caderno = Caderno(
                posto_id=posto.id,
                autor_id=usuario.id,
                status=StatusCaderno.ABERTO,
                aberto_em=now,
            )
            self.repo.add(caderno)
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            concorrente = self.repo.get_aberto_no_posto(posto.id)
            if concorrente is not None:
                raise self._build_conflict_error(concorrente, usuario) from exc
            raise AppError(
                status_code=409,
                codigo="CADERNO_ABERTO_NO_POSTO",
                mensagem="Já existe um caderno aberto neste posto.",
            ) from exc
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(caderno)
        return self._to_detail(
            caderno,
            usuario,
            aviso_recebimento=aviso_recebimento,
            caderno_recebido_id=caderno_recebido_id,
        )

    def listar(
        self,
        *,
        posto_id: uuid.UUID | None = None,
        autor_id: uuid.UUID | None = None,
        status: StatusCaderno | None = None,
        data_inicio: datetime | None = None,
        data_fim: datetime | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Caderno], int]:
        return self.repo.list_filtered(
            posto_id=posto_id,
            autor_id=autor_id,
            status=status,
            data_inicio=data_inicio,
            data_fim=data_fim,
            page=page,
            page_size=page_size,
        )

    def listar_timeline_posto(
        self, posto_id: uuid.UUID, page: int = 1, page_size: int = 30
    ) -> tuple[list[Caderno], int]:
        posto = self.posto_repo.get_by_id(posto_id)
        if posto is None:
            raise AppError(
                status_code=404,
                codigo="POSTO_NAO_ENCONTRADO",
                mensagem="Posto não encontrado.",
            )
        return self.repo.list_timeline_posto(posto_id, page=page, page_size=page_size)

    def obter(self, caderno_id: uuid.UUID, usuario: Usuario) -> CadernoDetailOut:
        caderno = self.repo.get_by_id(caderno_id)
        if caderno is None:
            raise AppError(
                status_code=404,
                codigo="CADERNO_NAO_ENCONTRADO",
                mensagem="Caderno não encontrado.",
            )
        # Leitura aberta (somente leitura) para todos os usuários autenticados (decisão de design confirmada)
        return self._to_detail(caderno, usuario)

    def atualizar(
        self,
        caderno_id: uuid.UUID,
        data: CadernoUpdateRequest,
        usuario: Usuario,
    ) -> CadernoDetailOut:
        caderno = self.repo.get_by_id(caderno_id)
        if caderno is None:
            raise AppError(
                status_code=404,
                codigo="CADERNO_NAO_ENCONTRADO",
                mensagem="Caderno não encontrado.",
            )

        antes = {"resumo_fechamento": caderno.resumo_fechamento}

        if caderno.status == StatusCaderno.FECHADO:
            if usuario.perfil != PerfilUsuario.SUPERVISOR:
                raise AppError(
                    status_code=403,
                    codigo="CADERNO_SOMENTE_LEITURA",
                    mensagem="Caderno fechado é somente leitura para empregados.",
                )
            motivo = _validate_motivo(data.motivo)
            if data.resumo_fechamento is not None:
                resumo = data.resumo_fechamento.strip()
                if len(resumo) < 5:
                    raise AppError(
                        status_code=422,
                        codigo="RESUMO_FECHAMENTO_OBRIGATORIO",
                        mensagem="O resumo de fechamento deve ter no mínimo 5 caracteres.",
                    )
                caderno.resumo_fechamento = resumo

            try:
                self.auditoria.registrar(
                    usuario_id=usuario.id,
                    acao="CORRIGIR_CADERNO",
                    entidade="caderno",
                    entidade_id=caderno.id,
                    motivo=motivo,
                    dados_antes=antes,
                    dados_depois={"resumo_fechamento": caderno.resumo_fechamento},
                )
                if caderno.autor_id != usuario.id:
                    self.notificacao.notificar_usuario(
                        usuario_id=caderno.autor_id,
                        tipo=TipoNotificacao.CADERNO_CORRIGIDO,
                        titulo="Caderno corrigido pelo Supervisor",
                        mensagem=f"{usuario.nome} corrigiu seu caderno no posto {caderno.posto.nome}. Motivo: {motivo}",
                        referencia_tipo="caderno",
                        referencia_id=caderno.id,
                    )
                self.db.commit()
            except Exception:
                self.db.rollback()
                raise
        else:
            if caderno.autor_id != usuario.id and usuario.perfil != PerfilUsuario.SUPERVISOR:
                raise AppError(
                    status_code=403,
                    codigo="ACESSO_NEGADO",
                    mensagem="Somente o autor ou um Supervisor pode alterar este caderno aberto.",
                )
            if data.resumo_fechamento is not None:
                caderno.resumo_fechamento = data.resumo_fechamento.strip()
            try:
                if usuario.perfil == PerfilUsuario.SUPERVISOR and caderno.autor_id != usuario.id:
                    self.auditoria.registrar(
                        usuario_id=usuario.id,
                        acao="ATUALIZAR_CADERNO_TERCEIRO",
                        entidade="caderno",
                        entidade_id=caderno.id,
                        motivo=data.motivo,
                        dados_antes=antes,
                        dados_depois={"resumo_fechamento": caderno.resumo_fechamento},
                    )
                self.db.commit()
            except Exception:
                self.db.rollback()
                raise

        self.db.refresh(caderno)
        return self._to_detail(caderno, usuario)

    def fechar(
        self,
        caderno_id: uuid.UUID,
        resumo_fechamento: str,
        usuario: Usuario,
    ) -> CadernoDetailOut:
        caderno = self.repo.get_by_id(caderno_id)
        if caderno is None:
            raise AppError(
                status_code=404,
                codigo="CADERNO_NAO_ENCONTRADO",
                mensagem="Caderno não encontrado.",
            )

        if caderno.status == StatusCaderno.FECHADO:
            raise AppError(
                status_code=409,
                codigo="CADERNO_JA_FECHADO",
                mensagem="Este caderno já está fechado.",
            )

        if caderno.autor_id != usuario.id and usuario.perfil != PerfilUsuario.SUPERVISOR:
            raise AppError(
                status_code=403,
                codigo="ACESSO_NEGADO",
                mensagem="Somente o autor ou um Supervisor pode fechar este caderno.",
            )

        resumo_limpo = resumo_fechamento.strip()
        if len(resumo_limpo) < 5:
            raise AppError(
                status_code=422,
                codigo="RESUMO_FECHAMENTO_OBRIGATORIO",
                mensagem="O resumo de fechamento é obrigatório e deve ter no mínimo 5 caracteres.",
            )

        now = utc_now()
        pendencias_ativas = self.pendencia_repo.list_by_posto(
            caderno.posto_id,
            status=StatusPendencia.PENDENTE,
        )
        snapshot = [_serialize_pendencia_snapshot(p) for p in pendencias_ativas]

        antes = {
            "status": caderno.status.value,
            "fechado_em": None,
            "fechado_por": None,
            "resumo_fechamento": caderno.resumo_fechamento,
        }

        try:
            caderno.status = StatusCaderno.FECHADO
            caderno.fechado_em = now
            caderno.fechado_por = usuario.id
            caderno.resumo_fechamento = resumo_limpo
            caderno.pendencias_snapshot = snapshot

            self.notificacao.notificar_posto(
                posto_id=caderno.posto_id,
                tipo=TipoNotificacao.CADERNO_FECHADO,
                titulo=f"Nova passagem de serviço em {caderno.posto.nome}",
                mensagem=f"{caderno.autor.nome} fechou o caderno do posto {caderno.posto.nome}.",
                referencia_tipo="caderno",
                referencia_id=caderno.id,
                excluir_usuario_id=caderno.autor_id,
            )

            self.auditoria.registrar(
                usuario_id=usuario.id,
                acao="FECHAR_CADERNO",
                entidade="caderno",
                entidade_id=caderno.id,
                dados_antes=antes,
                dados_depois={
                    "status": caderno.status.value,
                    "fechado_em": now.isoformat(),
                    "fechado_por": str(usuario.id),
                    "resumo_fechamento": resumo_limpo,
                    "pendencias_snapshot_count": len(snapshot),
                },
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(caderno)
        return self._to_detail(caderno, usuario)

    def receber(self, caderno_id: uuid.UUID, usuario: Usuario) -> CadernoDetailOut:
        caderno = self.repo.get_by_id(caderno_id)
        if caderno is None:
            raise AppError(
                status_code=404,
                codigo="CADERNO_NAO_ENCONTRADO",
                mensagem="Caderno não encontrado.",
            )

        if caderno.status != StatusCaderno.FECHADO:
            raise AppError(
                status_code=409,
                codigo="CADERNO_NAO_FECHADO",
                mensagem="Só é possível confirmar ciência de um caderno fechado.",
            )

        if caderno.autor_id == usuario.id:
            raise AppError(
                status_code=422,
                codigo="RECEBIMENTO_PROPRIO_AUTOR",
                mensagem="O autor do caderno não pode registrar ciência do próprio caderno.",
            )

        if usuario.perfil != PerfilUsuario.SUPERVISOR and usuario.posto_id != caderno.posto_id:
            raise AppError(
                status_code=403,
                codigo="RECEBIMENTO_NAO_PERMITIDO",
                mensagem="Somente usuários ativos do mesmo posto ou um Supervisor podem confirmar ciência.",
            )

        # RN-11: idempotente — se já recebido, retorna 200 sem alterar
        if caderno.recebido_em is not None:
            return self._to_detail(caderno, usuario)

        caderno.recebido_em = utc_now()
        caderno.recebido_por = usuario.id
        self.db.commit()
        self.db.refresh(caderno)
        return self._to_detail(caderno, usuario)

    def redirecionar(
        self,
        caderno_id: uuid.UUID,
        novo_posto_id: uuid.UUID,
        motivo: str,
        supervisor: Usuario,
    ) -> CadernoDetailOut:
        caderno = self.repo.get_by_id(caderno_id)
        if caderno is None:
            raise AppError(
                status_code=404,
                codigo="CADERNO_NAO_ENCONTRADO",
                mensagem="Caderno não encontrado.",
            )

        if caderno.status != StatusCaderno.FECHADO:
            raise AppError(
                status_code=409,
                codigo="CADERNO_NAO_FECHADO",
                mensagem="Somente cadernos fechados podem ser redirecionados.",
            )

        motivo_limpo = _validate_motivo(motivo)

        if novo_posto_id == caderno.posto_id:
            raise AppError(
                status_code=422,
                codigo="REDIRECIONAMENTO_MESMO_POSTO",
                mensagem="Selecione um posto diferente do posto atual do caderno.",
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
                mensagem="Não é possível redirecionar para um posto inativo.",
            )

        posto_anterior_id = caderno.posto_id
        posto_anterior_nome = caderno.posto.nome if caderno.posto else ""

        try:
            caderno.posto_id = novo_posto.id
            self.auditoria.registrar(
                usuario_id=supervisor.id,
                acao="REDIRECIONAR_CADERNO",
                entidade="caderno",
                entidade_id=caderno.id,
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
                tipo=TipoNotificacao.CADERNO_REDIRECIONADO,
                titulo=f"Caderno redirecionado para {novo_posto.nome}",
                mensagem=f"{supervisor.nome} redirecionou o caderno de {caderno.autor.nome} (antes em {posto_anterior_nome}) para o posto {novo_posto.nome}.",
                referencia_tipo="caderno",
                referencia_id=caderno.id,
                excluir_usuario_id=caderno.autor_id,
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(caderno)
        return self._to_detail(caderno, supervisor)

    def reabrir(
        self,
        caderno_id: uuid.UUID,
        motivo: str,
        supervisor: Usuario,
    ) -> CadernoDetailOut:
        caderno = self.repo.get_by_id(caderno_id)
        if caderno is None:
            raise AppError(
                status_code=404,
                codigo="CADERNO_NAO_ENCONTRADO",
                mensagem="Caderno não encontrado.",
            )

        if caderno.status != StatusCaderno.FECHADO:
            raise AppError(
                status_code=409,
                codigo="CADERNO_NAO_FECHADO",
                mensagem="Este caderno já está aberto.",
            )

        motivo_limpo = _validate_motivo(motivo)

        aberto_atual = self.repo.get_aberto_no_posto(caderno.posto_id)
        if aberto_atual is not None:
            raise self._build_conflict_error(aberto_atual, supervisor)

        antes = {
            "status": caderno.status.value,
            "fechado_em": caderno.fechado_em.isoformat() if caderno.fechado_em else None,
            "fechado_por": str(caderno.fechado_por) if caderno.fechado_por else None,
            "resumo_fechamento": caderno.resumo_fechamento,
            "recebido_em": caderno.recebido_em.isoformat() if caderno.recebido_em else None,
            "recebido_por": str(caderno.recebido_por) if caderno.recebido_por else None,
            "pendencias_snapshot": caderno.pendencias_snapshot,
        }

        try:
            caderno.status = StatusCaderno.ABERTO
            caderno.fechado_em = None
            caderno.fechado_por = None
            caderno.recebido_em = None
            caderno.recebido_por = None
            caderno.pendencias_snapshot = None

            self.auditoria.registrar(
                usuario_id=supervisor.id,
                acao="REABRIR_CADERNO",
                entidade="caderno",
                entidade_id=caderno.id,
                motivo=motivo_limpo,
                dados_antes=antes,
                dados_depois={"status": StatusCaderno.ABERTO.value},
            )

            if caderno.autor_id != supervisor.id:
                self.notificacao.notificar_usuario(
                    usuario_id=caderno.autor_id,
                    tipo=TipoNotificacao.CADERNO_REABERTO,
                    titulo="Caderno reaberto pelo Supervisor",
                    mensagem=f"{supervisor.nome} reabriu seu caderno no posto {caderno.posto.nome}. Motivo: {motivo_limpo}",
                    referencia_tipo="caderno",
                    referencia_id=caderno.id,
                )

            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            concorrente = self.repo.get_aberto_no_posto(caderno.posto_id)
            if concorrente is not None:
                raise self._build_conflict_error(concorrente, supervisor) from exc
            raise AppError(
                status_code=409,
                codigo="CADERNO_ABERTO_NO_POSTO",
                mensagem="Já existe um caderno aberto neste posto.",
            ) from exc
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(caderno)
        return self._to_detail(caderno, supervisor)
