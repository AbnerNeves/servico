import uuid

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.exceptions import AppError
from app.core.security import decode_access_token
from app.models.enums import PerfilUsuario
from app.models.usuario import Usuario


def _extract_user(request: Request, db: Session) -> Usuario:
    settings = get_settings()
    token = request.cookies.get(settings.cookie_access_name)
    if not token:
        raise AppError(
            status_code=401,
            codigo="NAO_AUTENTICADO",
            mensagem="Autenticação necessária para acessar este recurso.",
        )

    payload = decode_access_token(token)
    try:
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, KeyError) as exc:
        raise AppError(
            status_code=401,
            codigo="TOKEN_INVALIDO",
            mensagem="Token de acesso inválido.",
        ) from exc

    user = db.get(Usuario, user_id)
    if user is None or not user.ativo:
        raise AppError(
            status_code=401,
            codigo="USUARIO_INATIVO",
            mensagem="Usuário inativo ou inexistente.",
        )
    return user


def get_current_user_allow_password_change(
    request: Request,
    db: Session = Depends(get_db),
) -> Usuario:
    """Authenticates user even if deve_trocar_senha=True (for /me, /trocar-senha, /logout)."""
    return _extract_user(request, db)


def get_current_user(
    user: Usuario = Depends(get_current_user_allow_password_change),
) -> Usuario:
    """Blocks access to all domain routes until initial/reset password is changed."""
    if user.deve_trocar_senha:
        raise AppError(
            status_code=403,
            codigo="TROCA_SENHA_OBRIGATORIA",
            mensagem="Você precisa trocar sua senha antes de acessar o sistema.",
        )
    return user


def require_supervisor(
    user: Usuario = Depends(get_current_user),
) -> Usuario:
    if user.perfil != PerfilUsuario.SUPERVISOR:
        raise AppError(
            status_code=403,
            codigo="ACESSO_NEGADO",
            mensagem="Ação permitida somente para o perfil SUPERVISOR.",
        )
    return user
