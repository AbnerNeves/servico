import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.security import hash_password, validate_password_policy
from app.models.enums import PerfilUsuario
from app.models.posto import Posto
from app.models.usuario import Usuario

logger = logging.getLogger("passagem_servico.seed")


def run_seed(db: Session) -> None:
    settings = get_settings()

    posto = db.scalar(select(Posto).where(Posto.nome == settings.seed_posto_nome))
    if posto is None:
        posto = Posto(nome=settings.seed_posto_nome, ativo=True)
        db.add(posto)
        db.flush()
        logger.info("Posto inicial criado: %s", posto.nome)

    supervisor = db.scalar(
        select(Usuario).where(Usuario.login == settings.seed_supervisor_login.lower().strip())
    )
    if supervisor is None:
        validate_password_policy(settings.seed_supervisor_senha)
        supervisor = Usuario(
            login=settings.seed_supervisor_login.lower().strip(),
            nome=settings.seed_supervisor_nome,
            senha_hash=hash_password(settings.seed_supervisor_senha),
            perfil=PerfilUsuario.SUPERVISOR,
            posto_id=None,
            ativo=True,
            deve_trocar_senha=True,
        )
        db.add(supervisor)
        logger.info("Supervisor inicial criado: %s", supervisor.login)

    db.commit()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with SessionLocal() as session:
        run_seed(session)
