from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.rate_limit import login_rate_limiter
from app.core.security import (
    create_access_token,
    ensure_utc,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    utc_now,
    validate_password_policy,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.usuario import Usuario
from app.repositories.refresh_token_repo import RefreshTokenRepository
from app.repositories.usuario_repo import UsuarioRepository


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.usuario_repo = UsuarioRepository(db)
        self.refresh_repo = RefreshTokenRepository(db)
        self.settings = get_settings()

    def _issue_session_tokens(self, usuario: Usuario) -> tuple[str, str]:
        access_token = create_access_token(usuario.id, usuario.perfil.value)
        raw_refresh, refresh_hash = generate_refresh_token()
        now = utc_now()
        rt = RefreshToken(
            usuario_id=usuario.id,
            token_hash=refresh_hash,
            expira_em=now + timedelta(days=self.settings.refresh_token_days),
        )
        self.refresh_repo.add(rt)
        return access_token, raw_refresh

    def login(self, login: str, senha: str, client_ip: str) -> tuple[Usuario, str, str]:
        login_rate_limiter.check(client_ip)

        usuario = self.usuario_repo.get_by_login(login)
        if usuario is None:
            raise AppError(
                status_code=401,
                codigo="CREDENCIAIS_INVALIDAS",
                mensagem="Login ou senha inválidos.",
            )

        if not usuario.ativo:
            raise AppError(
                status_code=401,
                codigo="USUARIO_INATIVO",
                mensagem="Usuário desativado. Procure um Supervisor.",
            )

        now = utc_now()
        bloqueado_ate = ensure_utc(usuario.bloqueado_ate)
        if bloqueado_ate is not None and bloqueado_ate > now:
            raise AppError(
                status_code=423,
                codigo="CONTA_BLOQUEADA",
                mensagem="Conta temporariamente bloqueada devido a múltiplas tentativas falhas. Tente novamente mais tarde.",
                detalhes={"bloqueado_ate": bloqueado_ate.isoformat()},
            )

        if not verify_password(senha, usuario.senha_hash):
            usuario.tentativas_falhas += 1
            if usuario.tentativas_falhas >= self.settings.max_login_attempts:
                usuario.bloqueado_ate = now + timedelta(minutes=self.settings.lockout_minutes)
                self.db.commit()
                raise AppError(
                    status_code=423,
                    codigo="CONTA_BLOQUEADA",
                    mensagem="Conta temporariamente bloqueada por 15 minutos após 5 tentativas falhas.",
                    detalhes={"bloqueado_ate": usuario.bloqueado_ate.isoformat()},
                )
            self.db.commit()
            raise AppError(
                status_code=401,
                codigo="CREDENCIAIS_INVALIDAS",
                mensagem="Login ou senha inválidos.",
                detalhes={
                    "tentativas_restantes": self.settings.max_login_attempts
                    - usuario.tentativas_falhas
                },
            )

        usuario.tentativas_falhas = 0
        usuario.bloqueado_ate = None
        access_token, raw_refresh = self._issue_session_tokens(usuario)
        self.db.commit()
        self.db.refresh(usuario)
        return usuario, access_token, raw_refresh

    def refresh(self, raw_refresh_token: str | None) -> tuple[Usuario, str, str]:
        if not raw_refresh_token:
            raise AppError(
                status_code=401,
                codigo="TOKEN_INVALIDO",
                mensagem="Token de renovação ausente.",
            )

        token_hash = hash_refresh_token(raw_refresh_token)
        stored = self.refresh_repo.get_by_hash(token_hash)
        now = utc_now()

        if stored is None:
            raise AppError(
                status_code=401,
                codigo="TOKEN_INVALIDO",
                mensagem="Token de renovação inválido.",
            )

        if stored.revogado_em is not None:
            # Detecção de reutilização de refresh token rotacionado: revoga todas as sessões do usuário
            self.refresh_repo.revoke_all_for_user(stored.usuario_id, now)
            self.db.commit()
            raise AppError(
                status_code=401,
                codigo="TOKEN_INVALIDO",
                mensagem="Sessão revogada por segurança. Faça login novamente.",
            )

        expira_em = ensure_utc(stored.expira_em)
        if expira_em is None or expira_em <= now:
            stored.revogado_em = now
            self.db.commit()
            raise AppError(
                status_code=401,
                codigo="TOKEN_INVALIDO",
                mensagem="Sessão expirada. Faça login novamente.",
            )

        usuario = self.usuario_repo.get_by_id(stored.usuario_id)
        if usuario is None or not usuario.ativo:
            stored.revogado_em = now
            self.db.commit()
            raise AppError(
                status_code=401,
                codigo="USUARIO_INATIVO",
                mensagem="Usuário inativo ou inexistente.",
            )

        access_token = create_access_token(usuario.id, usuario.perfil.value)
        new_raw_refresh, new_refresh_hash = generate_refresh_token()
        new_rt = RefreshToken(
            usuario_id=usuario.id,
            token_hash=new_refresh_hash,
            expira_em=now + timedelta(days=self.settings.refresh_token_days),
        )
        self.refresh_repo.add(new_rt)
        stored.revogado_em = now
        stored.substituido_por = new_rt.id

        self.db.commit()
        self.db.refresh(usuario)
        return usuario, access_token, new_raw_refresh

    def logout(self, raw_refresh_token: str | None) -> None:
        if not raw_refresh_token:
            return
        token_hash = hash_refresh_token(raw_refresh_token)
        stored = self.refresh_repo.get_by_hash(token_hash)
        if stored is not None and stored.revogado_em is None:
            stored.revogado_em = utc_now()
            self.db.commit()

    def trocar_senha(
        self,
        usuario: Usuario,
        senha_atual: str,
        nova_senha: str,
    ) -> tuple[Usuario, str, str]:
        if not verify_password(senha_atual, usuario.senha_hash):
            raise AppError(
                status_code=400,
                codigo="SENHA_ATUAL_INCORRETA",
                mensagem="A senha atual informada está incorreta.",
            )

        validate_password_policy(nova_senha)

        if senha_atual == nova_senha:
            raise AppError(
                status_code=422,
                codigo="SENHA_IGUAL_ATUAL",
                mensagem="A nova senha deve ser diferente da senha atual.",
            )

        now = utc_now()
        usuario.senha_hash = hash_password(nova_senha)
        usuario.deve_trocar_senha = False
        usuario.tentativas_falhas = 0
        usuario.bloqueado_ate = None
        self.refresh_repo.revoke_all_for_user(usuario.id, now)
        access_token, raw_refresh = self._issue_session_tokens(usuario)
        self.db.commit()
        self.db.refresh(usuario)
        return usuario, access_token, raw_refresh
