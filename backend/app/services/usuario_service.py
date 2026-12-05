import uuid

from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import hash_password, utc_now, validate_password_policy
from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario
from app.repositories.posto_repo import PostoRepository
from app.repositories.refresh_token_repo import RefreshTokenRepository
from app.repositories.usuario_repo import UsuarioRepository
from app.schemas.usuario import UsuarioCreate, UsuarioUpdate
from app.services.auditoria_service import AuditoriaService


class UsuarioService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UsuarioRepository(db)
        self.posto_repo = PostoRepository(db)
        self.refresh_repo = RefreshTokenRepository(db)
        self.auditoria = AuditoriaService(db)

    def _validate_posto_for_perfil(
        self, perfil: PerfilUsuario, posto_id: uuid.UUID | None
    ) -> uuid.UUID | None:
        if perfil == PerfilUsuario.EMPREGADO:
            if posto_id is None:
                raise AppError(
                    status_code=422,
                    codigo="EMPREGADO_SEM_POSTO",
                    mensagem="Usuários com perfil EMPREGADO devem estar vinculados a um posto.",
                )
            posto = self.posto_repo.get_by_id(posto_id)
            if posto is None:
                raise AppError(
                    status_code=404,
                    codigo="POSTO_NAO_ENCONTRADO",
                    mensagem="Posto informado não foi encontrado.",
                )
            if not posto.ativo:
                raise AppError(
                    status_code=422,
                    codigo="POSTO_INATIVO",
                    mensagem="Não é possível vincular usuário a um posto inativo.",
                )
            return posto.id

        # SUPERVISOR não é preso a um posto
        return None

    def listar(
        self,
        *,
        posto_id: uuid.UUID | None = None,
        perfil: PerfilUsuario | None = None,
        ativo: bool | None = None,
        busca: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Usuario], int]:
        return self.repo.list_filtered(
            posto_id=posto_id,
            perfil=perfil,
            ativo=ativo,
            busca=busca,
            page=page,
            page_size=page_size,
        )

    def criar(self, data: UsuarioCreate, supervisor: Usuario) -> Usuario:
        login_norm = data.login.strip().lower()
        if self.repo.get_by_login(login_norm) is not None:
            raise AppError(
                status_code=409,
                codigo="LOGIN_DUPLICADO",
                mensagem="Já existe um usuário cadastrado com este login.",
            )

        validate_password_policy(data.senha)
        posto_id = self._validate_posto_for_perfil(data.perfil, data.posto_id)

        try:
            usuario = Usuario(
                login=login_norm,
                nome=data.nome.strip(),
                senha_hash=hash_password(data.senha),
                perfil=data.perfil,
                posto_id=posto_id,
                ativo=True,
                deve_trocar_senha=True,
            )
            self.repo.add(usuario)
            self.auditoria.registrar(
                usuario_id=supervisor.id,
                acao="CRIAR_USUARIO",
                entidade="usuario",
                entidade_id=usuario.id,
                dados_depois={
                    "login": usuario.login,
                    "nome": usuario.nome,
                    "perfil": usuario.perfil.value,
                    "posto_id": str(usuario.posto_id) if usuario.posto_id else None,
                    "ativo": usuario.ativo,
                },
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(usuario)
        return usuario

    def atualizar(
        self, usuario_id: uuid.UUID, data: UsuarioUpdate, supervisor: Usuario
    ) -> Usuario:
        usuario = self.repo.get_by_id(usuario_id)
        if usuario is None:
            raise AppError(
                status_code=404,
                codigo="USUARIO_NAO_ENCONTRADO",
                mensagem="Usuário não encontrado.",
            )

        novo_perfil = data.perfil if data.perfil is not None else usuario.perfil
        if usuario.id == supervisor.id and novo_perfil != PerfilUsuario.SUPERVISOR:
            raise AppError(
                status_code=422,
                codigo="AUTO_MODIFICACAO_PROIBIDA",
                mensagem="Você não pode rebaixar o próprio perfil de SUPERVISOR.",
            )

        antes = {
            "nome": usuario.nome,
            "perfil": usuario.perfil.value,
            "posto_id": str(usuario.posto_id) if usuario.posto_id else None,
        }

        novo_posto_id = data.posto_id if "posto_id" in data.model_fields_set else usuario.posto_id
        posto_validado = self._validate_posto_for_perfil(novo_perfil, novo_posto_id)

        if data.nome is not None:
            usuario.nome = data.nome.strip()
        usuario.perfil = novo_perfil
        usuario.posto_id = posto_validado

        depois = {
            "nome": usuario.nome,
            "perfil": usuario.perfil.value,
            "posto_id": str(usuario.posto_id) if usuario.posto_id else None,
        }

        try:
            self.auditoria.registrar(
                usuario_id=supervisor.id,
                acao="ATUALIZAR_USUARIO",
                entidade="usuario",
                entidade_id=usuario.id,
                dados_antes=antes,
                dados_depois=depois,
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(usuario)
        return usuario

    def resetar_senha(
        self, usuario_id: uuid.UUID, nova_senha: str, supervisor: Usuario
    ) -> Usuario:
        usuario = self.repo.get_by_id(usuario_id)
        if usuario is None:
            raise AppError(
                status_code=404,
                codigo="USUARIO_NAO_ENCONTRADO",
                mensagem="Usuário não encontrado.",
            )

        validate_password_policy(nova_senha)
        now = utc_now()

        try:
            usuario.senha_hash = hash_password(nova_senha)
            usuario.deve_trocar_senha = True
            usuario.tentativas_falhas = 0
            usuario.bloqueado_ate = None
            self.refresh_repo.revoke_all_for_user(usuario.id, now)
            self.auditoria.registrar(
                usuario_id=supervisor.id,
                acao="RESETAR_SENHA_USUARIO",
                entidade="usuario",
                entidade_id=usuario.id,
                dados_depois={"deve_trocar_senha": True},
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(usuario)
        return usuario

    def desativar(self, usuario_id: uuid.UUID, supervisor: Usuario) -> Usuario:
        usuario = self.repo.get_by_id(usuario_id)
        if usuario is None:
            raise AppError(
                status_code=404,
                codigo="USUARIO_NAO_ENCONTRADO",
                mensagem="Usuário não encontrado.",
            )
        if usuario.id == supervisor.id:
            raise AppError(
                status_code=422,
                codigo="AUTO_MODIFICACAO_PROIBIDA",
                mensagem="Você não pode desativar a si mesmo.",
            )

        antes = {"ativo": usuario.ativo}
        try:
            usuario.ativo = False
            self.refresh_repo.revoke_all_for_user(usuario.id, utc_now())
            self.auditoria.registrar(
                usuario_id=supervisor.id,
                acao="DESATIVAR_USUARIO",
                entidade="usuario",
                entidade_id=usuario.id,
                dados_antes=antes,
                dados_depois={"ativo": False},
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(usuario)
        return usuario

    def ativar(self, usuario_id: uuid.UUID, supervisor: Usuario) -> Usuario:
        usuario = self.repo.get_by_id(usuario_id)
        if usuario is None:
            raise AppError(
                status_code=404,
                codigo="USUARIO_NAO_ENCONTRADO",
                mensagem="Usuário não encontrado.",
            )

        antes = {"ativo": usuario.ativo}
        try:
            usuario.ativo = True
            usuario.tentativas_falhas = 0
            usuario.bloqueado_ate = None
            self.auditoria.registrar(
                usuario_id=supervisor.id,
                acao="ATIVAR_USUARIO",
                entidade="usuario",
                entidade_id=usuario.id,
                dados_antes=antes,
                dados_depois={"ativo": True},
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

        self.db.refresh(usuario)
        return usuario
