from datetime import datetime, timedelta
from urllib.parse import urlparse
import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import ensure_utc, utc_now
from app.models.apontamento import Apontamento
from app.models.enums import (
    PerfilUsuario,
    PrioridadePendencia,
    StatusApontamento,
    StatusCaderno,
    StatusPendencia,
    TipoEventoPendencia,
    TipoNotificacao,
)
from app.models.pendencia import Pendencia, PendenciaEvento
from app.models.usuario import Usuario
from app.repositories.apontamento_repo import ApontamentoRepository
from app.repositories.caderno_repo import CadernoRepository
from app.repositories.pendencia_repo import PendenciaRepository
from app.repositories.posto_repo import PostoRepository
from app.schemas.apontamento import (
    ApontamentoCreate,
    ApontamentoParaPendenciaRequest,
    ApontamentoUpdate,
)
from app.services.auditoria_service import AuditoriaService
from app.services.notificacao_service import NotificacaoService


def _validate_ocorrido_em(ocorrido_em: datetime) -> datetime:
    dt = ensure_utc(ocorrido_em)
    assert dt is not None
    limite = utc_now() + timedelta(minutes=5)
    if dt > limite:
        raise AppError(
            status_code=422,
            codigo="OCORRIDO_EM_FUTURO",
            mensagem="A data/hora informada em 'ocorrido_em' não pode estar mais de 5 minutos no futuro.",
        )
    return dt


def _validate_motivo(motivo: str | None) -> str:
    limpo = (motivo or "").strip()
    if len(limpo) < 10:
        raise AppError(
            status_code=422,
            codigo="MOTIVO_OBRIGATORIO",
            mensagem="A correção em caderno fechado exige um motivo com no mínimo 10 caracteres.",
            detalhes={"min_length": 10},
        )
    return limpo


def _validate_link(link: str | None) -> str | None:
    if link is None:
        return None
    limpo = link.strip()
    if not limpo:
        return None
    parsed = urlparse(limpo)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise AppError(
            status_code=422,
            codigo="LINK_INVALIDO",
            mensagem="O link deve ser uma URL válida iniciando com http:// ou https://.",
        )
    return limpo


class ApontamentoService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ApontamentoRepository(db)
        self.caderno_repo = CadernoRepository(db)
        self.pendencia_repo = PendenciaRepository(db)
        self.posto_repo = PostoRepository(db)
        self.auditoria = AuditoriaService(db)
        self.notificacao = NotificacaoService(db)

    def listar_por_caderno(self, caderno_id: uuid.UUID) -> list[Apontamento]:
        caderno = self.caderno_repo.get_by_id(caderno_id)
        if caderno is None:
            raise AppError(
                status_code=404,
                codigo="CADERNO_NAO_ENCONTRADO",
                mensagem="Caderno não encontrado.",
            )
        return self.repo.list_by_caderno(caderno_id)

    def criar(
        self,
        caderno_id: uuid.UUID,
        data: ApontamentoCreate,
        usuario: Usuario,
    ) -> Apontamento:
        caderno = self.caderno_repo.get_by_id(caderno_id)
        if caderno is None:
            raise AppError(
                status_code=404,
                codigo="CADERNO_NAO_ENCONTRADO",
                mensagem="Caderno não encontrado.",
            )

        ocorrido_utc = _validate_ocorrido_em(data.ocorrido_em)
        link_validado = _validate_link(data.link)
        now = utc_now()
        descricao_limpa = data.descricao.strip()
        if not descricao_limpa:
            raise AppError(
                status_code=422,
                codigo="VALIDACAO_ERRO",
                mensagem="A descrição do apontamento é obrigatória.",
            )

        if caderno.status == StatusCaderno.FECHADO:
            if usuario.perfil != PerfilUsuario.SUPERVISOR:
                raise AppError(
                    status_code=403,
                    codigo="CADERNO_SOMENTE_LEITURA",
                    mensagem="Não é possível adicionar apontamentos em um caderno fechado.",
                )
            motivo = _validate_motivo(data.motivo)
            try:
                apontamento = Apontamento(
                    caderno_id=caderno.id,
                    autor_id=usuario.id,
                    categoria=data.categoria,
                    descricao=descricao_limpa,
                    link=link_validado,
                    ocorrido_em=ocorrido_utc,
                    registrado_em=now,
                    status=StatusApontamento.ATIVO,
                )
                self.repo.add(apontamento)
                self.auditoria.registrar(
                    usuario_id=usuario.id,
                    acao="INCLUIR_APONTAMENTO_CORRETIVO",
                    entidade="apontamento",
                    entidade_id=apontamento.id,
                    motivo=motivo,
                    dados_depois={
                        "caderno_id": str(caderno.id),
                        "categoria": apontamento.categoria.value,
                        "descricao": apontamento.descricao,
                        "link": apontamento.link,
                        "ocorrido_em": ocorrido_utc.isoformat(),
                    },
                )
                if caderno.autor_id != usuario.id:
                    self.notificacao.notificar_usuario(
                        usuario_id=caderno.autor_id,
                        tipo=TipoNotificacao.CADERNO_CORRIGIDO,
                        titulo="Apontamento corretivo incluído pelo Supervisor",
                        mensagem=f"{usuario.nome} incluiu um apontamento corretivo no seu caderno do posto {caderno.posto.nome}. Motivo: {motivo}",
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
                    mensagem="Somente o autor do caderno ou um Supervisor pode adicionar apontamentos.",
                )
            try:
                apontamento = Apontamento(
                    caderno_id=caderno.id,
                    autor_id=usuario.id,
                    categoria=data.categoria,
                    descricao=descricao_limpa,
                    link=link_validado,
                    ocorrido_em=ocorrido_utc,
                    registrado_em=now,
                    status=StatusApontamento.ATIVO,
                )
                self.repo.add(apontamento)
                if usuario.perfil == PerfilUsuario.SUPERVISOR and caderno.autor_id != usuario.id:
                    self.auditoria.registrar(
                        usuario_id=usuario.id,
                        acao="CRIAR_APONTAMENTO_TERCEIRO",
                        entidade="apontamento",
                        entidade_id=apontamento.id,
                        motivo=data.motivo,
                        dados_depois={
                            "caderno_id": str(caderno.id),
                            "categoria": apontamento.categoria.value,
                            "descricao": apontamento.descricao,
                            "link": apontamento.link,
                            "ocorrido_em": ocorrido_utc.isoformat(),
                        },
                    )
                self.db.commit()
            except Exception:
                self.db.rollback()
                raise

        self.db.refresh(apontamento)
        return apontamento

    def atualizar(
        self,
        apontamento_id: uuid.UUID,
        data: ApontamentoUpdate,
        usuario: Usuario,
    ) -> Apontamento:
        apontamento = self.repo.get_by_id(apontamento_id)
        if apontamento is None:
            raise AppError(
                status_code=404,
                codigo="APONTAMENTO_NAO_ENCONTRADO",
                mensagem="Apontamento não encontrado.",
            )

        if apontamento.status == StatusApontamento.CANCELADO:
            raise AppError(
                status_code=409,
                codigo="APONTAMENTO_JA_CANCELADO",
                mensagem="Não é possível editar um apontamento cancelado.",
            )

        caderno = self.caderno_repo.get_by_id(apontamento.caderno_id)
        assert caderno is not None

        antes = {
            "categoria": apontamento.categoria.value,
            "descricao": apontamento.descricao,
            "link": apontamento.link,
            "ocorrido_em": ensure_utc(apontamento.ocorrido_em).isoformat()
            if apontamento.ocorrido_em
            else None,
        }

        if caderno.status == StatusCaderno.FECHADO:
            if usuario.perfil != PerfilUsuario.SUPERVISOR:
                raise AppError(
                    status_code=403,
                    codigo="CADERNO_SOMENTE_LEITURA",
                    mensagem="Não é possível editar apontamentos de um caderno fechado.",
                )
            motivo = _validate_motivo(data.motivo)
        else:
            if usuario.perfil != PerfilUsuario.SUPERVISOR and (
                caderno.autor_id != usuario.id or apontamento.autor_id != usuario.id
            ):
                raise AppError(
                    status_code=403,
                    codigo="ACESSO_NEGADO",
                    mensagem="Somente o autor do apontamento (em caderno aberto) ou um Supervisor pode editar este apontamento.",
                )
            motivo = data.motivo

        if data.categoria is not None:
            apontamento.categoria = data.categoria
        if data.descricao is not None:
            desc = data.descricao.strip()
            if not desc:
                raise AppError(
                    status_code=422,
                    codigo="VALIDACAO_ERRO",
                    mensagem="A descrição não pode ficar vazia.",
                )
            apontamento.descricao = desc
        if data.limpar_link:
            apontamento.link = None
        elif data.link is not None:
            apontamento.link = _validate_link(data.link)
        if data.ocorrido_em is not None:
            apontamento.ocorrido_em = _validate_ocorrido_em(data.ocorrido_em)

        depois = {
            "categoria": apontamento.categoria.value,
            "descricao": apontamento.descricao,
            "link": apontamento.link,
            "ocorrido_em": ensure_utc(apontamento.ocorrido_em).isoformat()
            if apontamento.ocorrido_em
            else None,
        }

        try:
            if caderno.status == StatusCaderno.FECHADO:
                self.auditoria.registrar(
                    usuario_id=usuario.id,
                    acao="CORRIGIR_APONTAMENTO",
                    entidade="apontamento",
                    entidade_id=apontamento.id,
                    motivo=motivo,
                    dados_antes=antes,
                    dados_depois=depois,
                )
                if caderno.autor_id != usuario.id:
                    self.notificacao.notificar_usuario(
                        usuario_id=caderno.autor_id,
                        tipo=TipoNotificacao.CADERNO_CORRIGIDO,
                        titulo="Apontamento corrigido pelo Supervisor",
                        mensagem=f"{usuario.nome} corrigiu um apontamento no seu caderno do posto {caderno.posto.nome}. Motivo: {motivo}",
                        referencia_tipo="caderno",
                        referencia_id=caderno.id,
                    )
            elif usuario.perfil == PerfilUsuario.SUPERVISOR and apontamento.autor_id != usuario.id:
                self.auditoria.registrar(
                    usuario_id=usuario.id,
                    acao="EDITAR_APONTAMENTO_TERCEIRO",
                    entidade="apontamento",
                    entidade_id=apontamento.id,
                    motivo=motivo,
                    dados_antes=antes,
                    dados_depois=depois,
                )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(apontamento)
        return apontamento

    def cancelar(
        self,
        apontamento_id: uuid.UUID,
        motivo: str | None,
        usuario: Usuario,
    ) -> Apontamento:
        apontamento = self.repo.get_by_id(apontamento_id)
        if apontamento is None:
            raise AppError(
                status_code=404,
                codigo="APONTAMENTO_NAO_ENCONTRADO",
                mensagem="Apontamento não encontrado.",
            )

        if apontamento.status == StatusApontamento.CANCELADO:
            raise AppError(
                status_code=409,
                codigo="APONTAMENTO_JA_CANCELADO",
                mensagem="Este apontamento já está cancelado.",
            )

        caderno = self.caderno_repo.get_by_id(apontamento.caderno_id)
        assert caderno is not None

        antes = {"status": apontamento.status.value}

        if caderno.status == StatusCaderno.FECHADO:
            if usuario.perfil != PerfilUsuario.SUPERVISOR:
                raise AppError(
                    status_code=403,
                    codigo="CADERNO_SOMENTE_LEITURA",
                    mensagem="Não é possível cancelar apontamentos de um caderno fechado.",
                )
            motivo_validado = _validate_motivo(motivo)
        else:
            if usuario.perfil != PerfilUsuario.SUPERVISOR and (
                caderno.autor_id != usuario.id or apontamento.autor_id != usuario.id
            ):
                raise AppError(
                    status_code=403,
                    codigo="ACESSO_NEGADO",
                    mensagem="Somente o autor do apontamento (em caderno aberto) ou um Supervisor pode cancelar este apontamento.",
                )
            motivo_validado = motivo

        try:
            apontamento.status = StatusApontamento.CANCELADO
            if caderno.status == StatusCaderno.FECHADO:
                self.auditoria.registrar(
                    usuario_id=usuario.id,
                    acao="CANCELAR_APONTAMENTO_CORRETIVO",
                    entidade="apontamento",
                    entidade_id=apontamento.id,
                    motivo=motivo_validado,
                    dados_antes=antes,
                    dados_depois={"status": StatusApontamento.CANCELADO.value},
                )
                if caderno.autor_id != usuario.id:
                    self.notificacao.notificar_usuario(
                        usuario_id=caderno.autor_id,
                        tipo=TipoNotificacao.CADERNO_CORRIGIDO,
                        titulo="Apontamento cancelado pelo Supervisor",
                        mensagem=f"{usuario.nome} cancelou um apontamento no seu caderno do posto {caderno.posto.nome}. Motivo: {motivo_validado}",
                        referencia_tipo="caderno",
                        referencia_id=caderno.id,
                    )
            elif usuario.perfil == PerfilUsuario.SUPERVISOR and apontamento.autor_id != usuario.id:
                self.auditoria.registrar(
                    usuario_id=usuario.id,
                    acao="CANCELAR_APONTAMENTO_TERCEIRO",
                    entidade="apontamento",
                    entidade_id=apontamento.id,
                    motivo=motivo_validado,
                    dados_antes=antes,
                    dados_depois={"status": StatusApontamento.CANCELADO.value},
                )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(apontamento)
        return apontamento

    def transformar_em_pendencia(
        self,
        apontamento_id: uuid.UUID,
        data: ApontamentoParaPendenciaRequest,
        usuario: Usuario,
    ) -> Pendencia:
        apontamento = self.repo.get_by_id(apontamento_id)
        if apontamento is None:
            raise AppError(
                status_code=404,
                codigo="APONTAMENTO_NAO_ENCONTRADO",
                mensagem="Apontamento não encontrado.",
            )

        if apontamento.status == StatusApontamento.CANCELADO:
            raise AppError(
                status_code=409,
                codigo="APONTAMENTO_JA_CANCELADO",
                mensagem="Não é possível transformar um apontamento cancelado em pendência.",
            )

        caderno = self.caderno_repo.get_by_id(apontamento.caderno_id)
        assert caderno is not None

        posto = self.posto_repo.get_by_id(caderno.posto_id)
        if posto is None or not posto.ativo:
            raise AppError(
                status_code=422,
                codigo="POSTO_INATIVO",
                mensagem="Não é possível criar pendência em um posto inativo.",
            )

        if usuario.perfil != PerfilUsuario.SUPERVISOR:
            if usuario.posto_id != caderno.posto_id:
                raise AppError(
                    status_code=403,
                    codigo="ACESSO_NEGADO",
                    mensagem="Somente usuários do mesmo posto ou um Supervisor podem transformar este apontamento em pendência.",
                )
            if caderno.status == StatusCaderno.ABERTO and caderno.autor_id != usuario.id:
                raise AppError(
                    status_code=403,
                    codigo="ACESSO_NEGADO",
                    mensagem="Em um caderno aberto, somente o autor ou um Supervisor pode transformar um apontamento em pendência.",
                )

        descricao = (data.descricao or apontamento.descricao).strip()
        prazo_utc = ensure_utc(data.prazo)

        try:
            pendencia = Pendencia(
                posto_id=caderno.posto_id,
                titulo=data.titulo.strip(),
                descricao=descricao,
                prioridade=data.prioridade,
                prazo=prazo_utc,
                status=StatusPendencia.PENDENTE,
                criado_por=usuario.id,
                origem_apontamento_id=apontamento.id,
            )
            self.pendencia_repo.add(pendencia)

            self.pendencia_repo.add_evento(
                PendenciaEvento(
                    pendencia_id=pendencia.id,
                    usuario_id=usuario.id,
                    tipo=TipoEventoPendencia.CRIADA,
                    comentario="Originada a partir de apontamento no caderno.",
                    dados={
                        "titulo": pendencia.titulo,
                        "prioridade": pendencia.prioridade.value,
                        "prazo": prazo_utc.isoformat() if prazo_utc else None,
                        "origem_apontamento_id": str(apontamento.id),
                        "caderno_id": str(caderno.id),
                    },
                )
            )

            if pendencia.prioridade == PrioridadePendencia.CRITICA:
                self.notificacao.notificar_posto(
                    posto_id=posto.id,
                    tipo=TipoNotificacao.PENDENCIA_CRITICA,
                    titulo=f"Pendência CRÍTICA em {posto.nome}",
                    mensagem=f"{usuario.nome} converteu um apontamento em pendência crítica: {pendencia.titulo}",
                    referencia_tipo="posto",
                    referencia_id=posto.id,
                    excluir_usuario_id=usuario.id,
                )

            if usuario.perfil == PerfilUsuario.SUPERVISOR:
                self.auditoria.registrar(
                    usuario_id=usuario.id,
                    acao="TRANSFORMAR_APONTAMENTO_EM_PENDENCIA",
                    entidade="pendencia",
                    entidade_id=pendencia.id,
                    dados_depois={
                        "posto_id": str(posto.id),
                        "origem_apontamento_id": str(apontamento.id),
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
