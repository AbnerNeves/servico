import logging
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.security import hash_password, validate_password_policy
from app.models.enums import PerfilUsuario
from app.models.posto import Posto
from app.models.usuario import Usuario

logger = logging.getLogger("passagem_servico.seed")

_UPPER = "ABCDEFGHJKLMNPQRSTUVWXYZ"
_LOWER = "abcdefghijkmnopqrstuvwxyz"
_DIGITS = "23456789"
_ALPHABET = _UPPER + _LOWER + _DIGITS


def generate_random_password(length: int = 16) -> str:
    """Gera senha alfanumérica criptograficamente segura (sem caracteres ambíguos)."""
    if length < 8:
        length = 8
    chars = [
        secrets.choice(_UPPER),
        secrets.choice(_LOWER),
        secrets.choice(_DIGITS),
        *(secrets.choice(_ALPHABET) for _ in range(length - 3)),
    ]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def run_seed(db: Session) -> str | None:
    """Cria o posto padrão e o primeiro usuário ADMIN (SUPERVISOR) de forma idempotente.

    Se SEED_SUPERVISOR_SENHA não for informada, gera automaticamente uma senha aleatória
    segura e a exibe uma única vez nos logs de inicialização. Em qualquer caso, o usuário
    é criado com deve_trocar_senha=True (troca obrigatória no primeiro login).
    """
    settings = get_settings()
    generated_password: str | None = None

    posto = db.scalar(select(Posto).where(Posto.nome == settings.seed_posto_nome))
    if posto is None:
        posto = Posto(nome=settings.seed_posto_nome, ativo=True)
        db.add(posto)
        db.flush()
        logger.info("Posto inicial criado: %s", posto.nome)

    admin_login = settings.seed_supervisor_login.lower().strip()
    supervisor = db.scalar(select(Usuario).where(Usuario.login == admin_login))
    if supervisor is None:
        configured_password = settings.seed_supervisor_senha.strip()
        if configured_password:
            senha_inicial = configured_password
        else:
            senha_inicial = generate_random_password(16)
            generated_password = senha_inicial

        validate_password_policy(senha_inicial)
        supervisor = Usuario(
            login=admin_login,
            nome=settings.seed_supervisor_nome.strip(),
            senha_hash=hash_password(senha_inicial),
            perfil=PerfilUsuario.SUPERVISOR,
            posto_id=None,
            ativo=True,
            deve_trocar_senha=True,
        )
        db.add(supervisor)
        if generated_password is not None:
            logger.warning(
                "======================================================================"
            )
            logger.warning(
                "USUARIO ADMIN INICIAL CRIADO | login: %s | senha temporaria: %s",
                supervisor.login,
                generated_password,
            )
            logger.warning(
                "Troca de senha obrigatoria no primeiro login (deve_trocar_senha=True)."
            )
            logger.warning(
                "======================================================================"
            )
        else:
            logger.info("Usuário ADMIN inicial criado: %s (troca de senha obrigatória)", supervisor.login)

    db.commit()
    return generated_password


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as session:
        run_seed(session)
