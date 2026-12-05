from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.deps import get_current_user_allow_password_change
from app.models.usuario import Usuario
from app.schemas.auth import AuthMeResponse, LoginRequest, TrocarSenhaRequest
from app.schemas.common import MensagemResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Autenticação"])


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.cookie_access_name,
        value=access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_minutes * 60,
        path="/",
    )
    response.set_cookie(
        key=settings.cookie_refresh_name,
        value=refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.refresh_token_days * 24 * 3600,
        path="/api/auth",
    )


def _clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(key=settings.cookie_access_name, path="/")
    response.delete_cookie(key=settings.cookie_refresh_name, path="/api/auth")


def _get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@router.post("/login", response_model=AuthMeResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthMeResponse:
    service = AuthService(db)
    usuario, access_token, refresh_token = service.login(
        login=payload.login,
        senha=payload.senha,
        client_ip=_get_client_ip(request),
    )
    _set_auth_cookies(response, access_token, refresh_token)
    return AuthMeResponse.model_validate(usuario)


@router.post("/refresh", response_model=AuthMeResponse)
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthMeResponse:
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.cookie_refresh_name)
    service = AuthService(db)
    usuario, access_token, new_refresh = service.refresh(raw_refresh)
    _set_auth_cookies(response, access_token, new_refresh)
    return AuthMeResponse.model_validate(usuario)


@router.post("/logout", response_model=MensagemResponse)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> MensagemResponse:
    settings = get_settings()
    raw_refresh = request.cookies.get(settings.cookie_refresh_name)
    AuthService(db).logout(raw_refresh)
    _clear_auth_cookies(response)
    return MensagemResponse(mensagem="Sessão encerrada com sucesso.")


@router.post("/trocar-senha", response_model=AuthMeResponse)
def trocar_senha(
    payload: TrocarSenhaRequest,
    response: Response,
    usuario: Usuario = Depends(get_current_user_allow_password_change),
    db: Session = Depends(get_db),
) -> AuthMeResponse:
    service = AuthService(db)
    updated, access_token, refresh_token = service.trocar_senha(
        usuario=usuario,
        senha_atual=payload.senha_atual,
        nova_senha=payload.nova_senha,
    )
    _set_auth_cookies(response, access_token, refresh_token)
    return AuthMeResponse.model_validate(updated)


@router.get("/me", response_model=AuthMeResponse)
def me(
    usuario: Usuario = Depends(get_current_user_allow_password_change),
) -> AuthMeResponse:
    return AuthMeResponse.model_validate(usuario)
