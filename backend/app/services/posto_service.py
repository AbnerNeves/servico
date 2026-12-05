import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.posto import Posto
from app.models.usuario import Usuario
from app.repositories.caderno_repo import CadernoRepository
from app.repositories.pendencia_repo import PendenciaRepository
from app.repositories.posto_repo import PostoRepository
from app.schemas.posto import PostoCreate, PostoOut, PostoUpdate
from app.services.auditoria_service import AuditoriaService


class PostoService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = PostoRepository(db)
        self.caderno_repo = CadernoRepository(db)
        self.pendencia_repo = PendenciaRepository(db)
        self.auditoria = AuditoriaService(db)

    def _to_out(self, posto: Posto, pendencias_count: int) -> PostoOut:
        caderno_aberto = self.caderno_repo.get_aberto_no_posto(posto.id)
        return PostoOut(
            id=posto.id,
            nome=posto.nome,
            ativo=posto.ativo,
            criado_em=posto.criado_em,
            atualizado_em=posto.atualizado_em,
            caderno_aberto_id=caderno_aberto.id if caderno_aberto else None,
            caderno_aberto_autor_nome=caderno_aberto.autor.nome if caderno_aberto else None,
            pendencias_abertas_count=pendencias_count,
        )

    def listar(self, apenas_ativos: bool | None = None) -> list[PostoOut]:
        postos = self.repo.list_all(apenas_ativos=apenas_ativos)
        counts = self.pendencia_repo.count_abertas_por_posto()
        return [self._to_out(p, counts.get(p.id, 0)) for p in postos]

    def obter(self, posto_id: uuid.UUID) -> PostoOut:
        posto = self.repo.get_by_id(posto_id)
        if posto is None:
            raise AppError(
                status_code=404,
                codigo="POSTO_NAO_ENCONTRADO",
                mensagem="Posto não encontrado.",
            )
        counts = self.pendencia_repo.count_abertas_por_posto()
        return self._to_out(posto, counts.get(posto.id, 0))

    def criar(self, data: PostoCreate, supervisor: Usuario) -> PostoOut:
        nome_limpo = data.nome.strip()
        if self.repo.get_by_nome(nome_limpo) is not None:
            raise AppError(
                status_code=409,
                codigo="POSTO_NOME_DUPLICADO",
                mensagem="Já existe um posto cadastrado com este nome.",
            )

        try:
            posto = Posto(nome=nome_limpo, ativo=data.ativo)
            self.repo.add(posto)
            self.auditoria.registrar(
                usuario_id=supervisor.id,
                acao="CRIAR_POSTO",
                entidade="posto",
                entidade_id=posto.id,
                dados_depois={"nome": posto.nome, "ativo": posto.ativo},
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(posto)
        return self._to_out(posto, 0)

    def atualizar(
        self, posto_id: uuid.UUID, data: PostoUpdate, supervisor: Usuario
    ) -> PostoOut:
        posto = self.repo.get_by_id(posto_id)
        if posto is None:
            raise AppError(
                status_code=404,
                codigo="POSTO_NAO_ENCONTRADO",
                mensagem="Posto não encontrado.",
            )

        antes = {"nome": posto.nome, "ativo": posto.ativo}

        if data.nome is not None:
            nome_limpo = data.nome.strip()
            existente = self.repo.get_by_nome(nome_limpo)
            if existente is not None and existente.id != posto.id:
                raise AppError(
                    status_code=409,
                    codigo="POSTO_NOME_DUPLICADO",
                    mensagem="Já existe outro posto cadastrado com este nome.",
                )
            posto.nome = nome_limpo

        if data.ativo is not None:
            posto.ativo = data.ativo

        depois = {"nome": posto.nome, "ativo": posto.ativo}

        try:
            self.auditoria.registrar(
                usuario_id=supervisor.id,
                acao="ATUALIZAR_POSTO",
                entidade="posto",
                entidade_id=posto.id,
                dados_antes=antes,
                dados_depois=depois,
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(posto)
        counts = self.pendencia_repo.count_abertas_por_posto()
        return self._to_out(posto, counts.get(posto.id, 0))
