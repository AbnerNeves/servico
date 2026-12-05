from datetime import datetime, timedelta
import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import ensure_utc, utc_now
from app.models.apontamento import Apontamento
from app.models.enums import (
    PerfilUsuario,
    StatusApontamento,
    StatusCaderno,
    TipoNotificacao,
)
from app.models.usuario import Usuario
from app.repositories.apontamento_repo import ApontamentoRepository
from app.repositories.caderno_repo import CadernoRepository
from app.schemas.apontamento import ApontamentoCreate, ApontamentoUpdate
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


class ApontamentoService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ApontamentoRepository(db)
        self.caderno_repo = CadernoRepository(db)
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
            if caderno.autor_id != usuario.id and usuario.perfil != PerfilUsuario.SUPERVISOR:
                raise AppError(
                    status_code=403,
                    codigo="ACESSO_NEGADO",
                    mensagem="Somente o autor do caderno ou um Supervisor pode editar este apontamento.",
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
        if data.ocorrido_em is not None:
            apontamento.ocorrido_em = _validate_ocorrido_em(data.ocorrido_em)

        depois = {
            "categoria": apontamento.categoria.value,
            "descricao": apontamento.descricao,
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
            if caderno.autor_id != usuario.id and usuario.perfil != PerfilUsuario.SUPERVISOR:
                raise AppError(
                    status_code=403,
                    codigo="ACESSO_NEGADO",
                    mensagem="Somente o autor do caderno ou um Supervisor pode cancelar este apontamento.",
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
