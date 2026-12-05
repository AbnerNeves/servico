from datetime import datetime, timedelta, timezone
import hashlib
import re
import secrets
import uuid

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
import jwt

from app.core.config import get_settings
from app.core.exceptions import AppError

_ph = PasswordHasher()

_LETTER_RE = re.compile(r"[A-Za-z]")
_DIGIT_RE = re.compile(r"[0-9]")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def validate_password_policy(senha: str) -> None:
    if len(senha) < 8 or not _LETTER_RE.search(senha) or not _DIGIT_RE.search(senha):
        raise AppError(
            status_code=422,
            codigo="SENHA_FRACA",
            mensagem="A senha deve ter no mínimo 8 caracteres e conter letras e números.",
            detalhes={"min_length": 8, "requires_letters_and_digits": True},
        )


def hash_password(senha: str) -> str:
    return _ph.hash(senha)


def verify_password(senha: str, senha_hash: str) -> bool:
    try:
        return _ph.verify(senha_hash, senha)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def create_access_token(user_id: uuid.UUID, perfil: str) -> str:
    settings = get_settings()
    now = utc_now()
    payload = {
        "sub": str(user_id),
        "perfil": perfil,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_minutes)).timestamp()),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.PyJWTError as exc:
        raise AppError(
            status_code=401,
            codigo="TOKEN_INVALIDO",
            mensagem="Sessão expirada ou inválida. Faça login novamente.",
        ) from exc

    if payload.get("type") != "access" or not payload.get("sub"):
        raise AppError(
            status_code=401,
            codigo="TOKEN_INVALIDO",
            mensagem="Token de acesso inválido.",
        )
    return payload


def generate_refresh_token() -> tuple[str, str]:
    raw_token = secrets.token_urlsafe(48)
    token_hash = hash_refresh_token(raw_token)
    return raw_token, token_hash


def hash_refresh_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
